import AVFoundation
import AudioToolbox
import Flutter
import Speech
import FirebaseAuth
import FirebaseCore
import UIKit
import Vision

@main
@objc class AppDelegate: FlutterAppDelegate, FlutterImplicitEngineDelegate {
  override func application(
    _ application: UIApplication,
    didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
  ) -> Bool {
    return super.application(application, didFinishLaunchingWithOptions: launchOptions)
  }

  func didInitializeImplicitFlutterEngine(_ engineBridge: FlutterImplicitEngineBridge) {
    if let registrar = engineBridge.pluginRegistry.registrar(forPlugin: "TrustKeyperAuthCallbacks") {
      FirebaseAuthCallbackPlugin.register(with: registrar)
    }
    if let registrar = engineBridge.pluginRegistry.registrar(forPlugin: "TK2Listen") {
      TK2ListenPlugin.register(with: registrar)
    }
    if let registrar = engineBridge.pluginRegistry.registrar(forPlugin: "TK2Alert") {
      TK2AlertPlugin.register(with: registrar)
    }
    if let registrar = engineBridge.pluginRegistry.registrar(forPlugin: "TK2Cheque") {
      TK2ChequePlugin.register(with: registrar)
    }
    GeneratedPluginRegistrant.register(with: engineBridge.pluginRegistry)
  }
}

final class FirebaseAuthCallbackPlugin: NSObject, FlutterPlugin, FlutterSceneLifeCycleDelegate {
  private let appID: () -> String?
  private let forwardToAuth: (URL) -> Void

  init(
    appID: @escaping () -> String? = {
      FirebaseApp.app()?.options.googleAppID ?? FirebaseOptions.defaultOptions()?.googleAppID
    },
    forwardToAuth: @escaping (URL) -> Void = { url in
      if let app = FirebaseApp.app() {
        _ = Auth.auth(app: app).canHandle(url)
      }
    }
  ) {
    self.appID = appID
    self.forwardToAuth = forwardToAuth
    super.init()
  }

  static func register(with registrar: FlutterPluginRegistrar) {
    let plugin = FirebaseAuthCallbackPlugin()
    registrar.publish(plugin)
    registrar.addApplicationDelegate(plugin)
    registrar.addSceneDelegate(plugin)
  }

  func handleCallbacks(_ urls: [URL]) -> Bool {
    guard let appID = appID(), !appID.isEmpty else { return false }
    let scheme = "app-" + appID.replacingOccurrences(of: ":", with: "-").lowercased()
    var handled = false
    for url in urls where url.scheme?.lowercased() == scheme
      && url.host?.lowercased() == "firebaseauth" && url.path == "/link" {
      forwardToAuth(url)
      handled = true
    }
    return handled
  }

  func application(
    _ application: UIApplication,
    open url: URL,
    options: [UIApplication.OpenURLOptionsKey: Any] = [:]
  ) -> Bool {
    return handleCallbacks([url])
  }

  func scene(_ scene: UIScene, openURLContexts urlContexts: Set<UIOpenURLContext>) -> Bool {
    return handleCallbacks(urlContexts.map { $0.url })
  }

  @objc(scene:willConnectToSession:options:)
  func scene(
    _ scene: UIScene,
    willConnectTo session: UISceneSession,
    options connectionOptions: UIScene.ConnectionOptions?
  ) -> Bool {
    return handleCallbacks(connectionOptions?.urlContexts.map { $0.url } ?? [])
  }
}

/// TK2 "new visit" bell. Channel "tk2/alert", method "ring": plays the bell
/// loudly (also on silent) and vibrates. Returns false when it cannot play.
final class TK2AlertPlugin: NSObject, FlutterPlugin, AVAudioPlayerDelegate {
  private let sound: String
  private var player: AVAudioPlayer?

  init(sound: String) {
    self.sound = sound
    super.init()
  }

  static func register(with registrar: FlutterPluginRegistrar) {
    let plugin = TK2AlertPlugin(sound: registrar.lookupKey(forAsset: "assets/sounds/new-visit.m4a"))
    let calls = FlutterMethodChannel(name: "tk2/alert", binaryMessenger: registrar.messenger())
    registrar.addMethodCallDelegate(plugin, channel: calls)
  }

  func handle(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
    guard call.method == "ring" else { result(FlutterMethodNotImplemented); return }
    AudioServicesPlaySystemSound(kSystemSoundID_Vibrate)
    let session = AVAudioSession.sharedInstance()
    // The call assistant is using the microphone: do not ring over the call.
    if session.category == .playAndRecord { result(true); return }
    guard let path = Bundle.main.path(forResource: sound, ofType: nil) else { result(false); return }
    do {
      try session.setCategory(.playback, mode: .default, options: [.duckOthers])
      try session.setActive(true)
      let bell = try AVAudioPlayer(contentsOf: URL(fileURLWithPath: path))
      bell.delegate = self
      bell.volume = 1
      player = bell
      result(bell.play())
    } catch {
      result(false)
    }
  }

  func audioPlayerDidFinishPlaying(_ finished: AVAudioPlayer, successfully flag: Bool) {
    guard finished === player else { return }
    player = nil
    // Let music that was turned down come back, unless listening has started.
    let session = AVAudioSession.sharedInstance()
    if session.category == .playback {
      try? session.setActive(false, options: .notifyOthersOnDeactivation)
    }
  }
}

/// Reads the printed text of a cancelled cheque on the phone, so nothing is
/// uploaded. Channel "tk2/cheque", method "readText": photo bytes in, the
/// lines of text out, top to bottom.
final class TK2ChequePlugin: NSObject, FlutterPlugin {
  static func register(with registrar: FlutterPluginRegistrar) {
    let calls = FlutterMethodChannel(name: "tk2/cheque", binaryMessenger: registrar.messenger())
    registrar.addMethodCallDelegate(TK2ChequePlugin(), channel: calls)
  }

  func handle(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
    guard call.method == "readText" else { result(FlutterMethodNotImplemented); return }
    guard let photo = (call.arguments as? FlutterStandardTypedData)?.data else {
      result(FlutterError(code: "photo", message: nil, details: nil))
      return
    }
    DispatchQueue.global(qos: .userInitiated).async {
      let request = VNRecognizeTextRequest()
      request.recognitionLevel = .accurate
      request.usesLanguageCorrection = false
      var lines: [String]?
      if (try? VNImageRequestHandler(data: photo, options: [:]).perform([request])) != nil {
        lines = (request.results ?? [])
          .sorted { $0.boundingBox.midY > $1.boundingBox.midY }
          .compactMap { $0.topCandidates(1).first?.string }
      }
      DispatchQueue.main.async {
        result(lines ?? FlutterError(code: "read", message: nil, details: nil))
      }
    }
  }
}

/// TK2 call assistant: listens with the microphone, writes the words live with
/// Apple's speech service (on the phone when the iPhone supports it, so it also
/// works without internet), and records the audio to a file for the
/// TrustKeyper server. Channel "tk2/listen" (start/stop), events
/// "tk2/listen/events" ({text, final, status, file}).
final class TK2ListenPlugin: NSObject, FlutterPlugin, FlutterStreamHandler {
  private var sink: FlutterEventSink?
  private let engine = AVAudioEngine()
  private var request: SFSpeechAudioBufferRecognitionRequest?
  private var task: SFSpeechRecognitionTask?
  private var file: AVAudioFile?
  private var fileURL: URL?
  private var language = "en-IN"

  static func register(with registrar: FlutterPluginRegistrar) {
    let plugin = TK2ListenPlugin()
    let calls = FlutterMethodChannel(name: "tk2/listen", binaryMessenger: registrar.messenger())
    registrar.addMethodCallDelegate(plugin, channel: calls)
    FlutterEventChannel(name: "tk2/listen/events", binaryMessenger: registrar.messenger()).setStreamHandler(plugin)
    NotificationCenter.default.addObserver(
      plugin, selector: #selector(interrupted(_:)), name: AVAudioSession.interruptionNotification, object: nil)
  }

  func onListen(withArguments arguments: Any?, eventSink events: @escaping FlutterEventSink) -> FlutterError? {
    sink = events
    return nil
  }

  func onCancel(withArguments arguments: Any?) -> FlutterError? {
    sink = nil
    return nil
  }

  private func send(_ event: [String: Any]) {
    DispatchQueue.main.async { self.sink?(event) }
  }

  func handle(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
    switch call.method {
    case "start":
      language = (call.arguments as? [String: Any])?["language"] as? String ?? "en-IN"
      AVAudioSession.sharedInstance().requestRecordPermission { micOK in
        SFSpeechRecognizer.requestAuthorization { speech in
          DispatchQueue.main.async {
            guard micOK else { result(false); return }
            do {
              try self.begin(liveWords: speech == .authorized)
              result(true)
            } catch {
              result(false)
            }
          }
        }
      }
    case "stop":
      finish(status: "stopped")
      result(nil)
    default:
      result(FlutterMethodNotImplemented)
    }
  }

  private func begin(liveWords: Bool) throws {
    finish(status: nil)
    let session = AVAudioSession.sharedInstance()
    // Voice processing on the mic: echo and noise removal for speaker calls.
    try session.setCategory(.playAndRecord, mode: .voiceChat, options: [.defaultToSpeaker, .allowBluetooth])
    try session.setActive(true, options: .notifyOthersOnDeactivation)

    let input = engine.inputNode
    try? input.setVoiceProcessingEnabled(true)
    let format = input.outputFormat(forBus: 0)
    let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("tk2-calls", isDirectory: true)
    try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
    let url = dir.appendingPathComponent("call-\(Int(Date().timeIntervalSince1970)).caf")
    file = try AVAudioFile(forWriting: url, settings: format.settings)
    fileURL = url

    var status = "offline"
    if liveWords, let recognizer = SFSpeechRecognizer(locale: Locale(identifier: language)), recognizer.isAvailable {
      let req = SFSpeechAudioBufferRecognitionRequest()
      req.shouldReportPartialResults = true
      if #available(iOS 16.0, *) { req.addsPunctuation = true }
      if recognizer.supportsOnDeviceRecognition { req.requiresOnDeviceRecognition = true }
      request = req
      task = recognizer.recognitionTask(with: req) { [weak self] res, err in
        guard let self = self else { return }
        if let res = res {
          self.send(["text": res.bestTranscription.formattedString, "final": res.isFinal])
          // Apple ends a task after a pause or about a minute: start a new one.
          if res.isFinal, self.engine.isRunning { self.restartWords() }
        } else if err != nil, self.engine.isRunning {
          self.restartWords()
        }
      }
      status = "listening"
    }

    input.installTap(onBus: 0, bufferSize: 1024, format: format) { [weak self] buffer, _ in
      self?.request?.append(buffer)
      try? self?.file?.write(from: buffer)
    }
    engine.prepare()
    try engine.start()
    send(["status": status])
  }

  private func restartWords() {
    request?.endAudio()
    task?.cancel()
    guard let recognizer = SFSpeechRecognizer(locale: Locale(identifier: language)), recognizer.isAvailable else {
      request = nil
      task = nil
      send(["status": "offline"])
      return
    }
    let req = SFSpeechAudioBufferRecognitionRequest()
    req.shouldReportPartialResults = true
    if recognizer.supportsOnDeviceRecognition { req.requiresOnDeviceRecognition = true }
    request = req
    task = recognizer.recognitionTask(with: req) { [weak self] res, err in
      guard let self = self else { return }
      if let res = res {
        self.send(["text": res.bestTranscription.formattedString, "final": res.isFinal])
        if res.isFinal, self.engine.isRunning { self.restartWords() }
      } else if err != nil, self.engine.isRunning {
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.restartWords() }
      }
    }
  }

  private func finish(status: String?) {
    if engine.isRunning {
      engine.inputNode.removeTap(onBus: 0)
      engine.stop()
    }
    request?.endAudio()
    task?.finish()
    request = nil
    task = nil
    file = nil
    let saved = fileURL?.path ?? ""
    fileURL = nil
    try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    if let status = status { send(["status": status, "file": saved]) }
  }

  /// A phone call takes the microphone: iPhone does not let apps listen during it.
  @objc private func interrupted(_ note: Notification) {
    guard let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
          AVAudioSession.InterruptionType(rawValue: raw) == .began, engine.isRunning else { return }
    finish(status: "interrupted")
  }
}
