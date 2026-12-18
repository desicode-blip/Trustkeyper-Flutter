"""Python port of test/camera-orientation.test.js; callable/data contracts preserved."""

from backend.shared.compat import *


def exif(orientation=UNDEFINED, order=UNDEFINED, *_extra):
    if order is UNDEFINED:
        order = "II"
    tiff = call(get(Buffer, "alloc", False), 26)
    call(get(tiff, "write", False), order)

    def _fn1(value=UNDEFINED, offset=UNDEFINED, *_extra):
        return (
            call(get(tiff, "writeUInt16LE", False), value, offset)
            if truth(binary("===", order, "II"))
            else call(get(tiff, "writeUInt16BE", False), value, offset)
        )
        return UNDEFINED

    short = _fn1

    def _fn2(value=UNDEFINED, offset=UNDEFINED, *_extra):
        return (
            call(get(tiff, "writeUInt32LE", False), value, offset)
            if truth(binary("===", order, "II"))
            else call(get(tiff, "writeUInt32BE", False), value, offset)
        )
        return UNDEFINED

    long = _fn2
    call(short, 42, 2)
    call(long, 8, 4)
    call(short, 1, 8)
    call(short, 274, 10)
    call(short, 3, 12)
    call(long, 1, 14)
    call(short, orientation, 18)
    body = call(
        get(Buffer, "concat", False),
        array([call(get(Buffer, "from", False), "Exif\u0000\u0000"), tiff]),
    )
    marker = call(get(Buffer, "from", False), array([255, 225, 0, 0]))
    call(
        get(marker, "writeUInt16BE", False),
        binary("+", get(body, "length", False), 2),
        2,
    )
    return call(
        get(Buffer, "concat", False),
        array(
            [
                call(get(jpeg, "subarray", False), 0, 2),
                marker,
                body,
                call(get(jpeg, "subarray", False), 2),
            ]
        ),
    )
    return UNDEFINED


from test_ported.support import assertions as js_assert
from test_ported.support import test
from backend.infrastructure.files.pdf import PDFDocument
from backend.infrastructure.files.camera_orientation import cameraOrientation, cameraPageLayout
from backend.infrastructure.files.agreement_import_files import validateImportedPages

jpeg = call(
    get(Buffer, "from", False),
    "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCAGQASwDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD9U6KKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKAP/2Q==",
    "base64",
)


def _fn3(*_extra):
    for _item4 in iterable(array(["II", "MM"])):
        order = _item4
        orientation = 1
        while truth(binary("<=", orientation, 8)):
            call(
                get(js_assert, "equal", False),
                call(cameraOrientation, call(exif, orientation, order)),
                orientation,
            )
            update_local(orientation, (orientation := binary("+", orientation, 1)))
    call(get(js_assert, "equal", False), call(cameraOrientation, jpeg), 1)
    call(get(js_assert, "equal", False), call(cameraOrientation, call(exif, 0)), 1)
    length = 0
    while truth(binary("<", length, 38)):
        call(
            get(js_assert, "equal", False),
            call(
                cameraOrientation,
                call(get(call(exif, 6), "subarray", False), 0, length),
            ),
            1,
        )
        update_local(length, (length := binary("+", length, 1)))
    oversizedDirectory = call(exif, 6)
    call(get(oversizedDirectory, "writeUInt32LE", False), 4294967295, 16)
    call(get(js_assert, "equal", False), call(cameraOrientation, oversizedDirectory), 1)
    return UNDEFINED


call(
    test,
    "camera EXIF handles both byte orders and all rotations; absent, truncated and invalid tags are bounded",
    _fn3,
)


def _fn5(*_extra):
    topLeft = array(
        [
            array([0, 400]),
            array([300, 400]),
            array([300, 0]),
            array([0, 0]),
            array([0, 300]),
            array([400, 300]),
            array([400, 0]),
            array([0, 0]),
        ]
    )
    orientation = 1
    while truth(binary("<=", orientation, 8)):
        layout = call(cameraPageLayout, orientation, 300, 400)
        _v6 = get(layout, "matrix", False)
        scaleX = get(_v6, 0)
        shearY = get(_v6, 1)
        shearX = get(_v6, 2)
        scaleY = get(_v6, 3)
        offsetX = get(_v6, 4)
        offsetY = get(_v6, 5)

        def _fn7(horizontal=UNDEFINED, vertical=UNDEFINED, *_extra):
            return array(
                [
                    binary(
                        "+",
                        binary(
                            "+",
                            binary("*", scaleX, horizontal),
                            binary("*", shearX, vertical),
                        ),
                        offsetX,
                    ),
                    binary(
                        "+",
                        binary(
                            "+",
                            binary("*", shearY, horizontal),
                            binary("*", scaleY, vertical),
                        ),
                        offsetY,
                    ),
                ]
            )
            return UNDEFINED

        transform = _fn7
        call(
            get(js_assert, "deepEqual", False),
            call(transform, 0, 400),
            get(topLeft, binary("-", orientation, 1), False),
        )
        for _item8 in iterable(
            array([array([0, 0]), array([300, 0]), array([0, 400]), array([300, 400])])
        ):
            corner = _item8
            mapped = call(transform, *iterable(corner))
            call(
                get(js_assert, "ok", False),
                (
                    binary("<=", get(mapped, 1, False), get(layout, "height", False))
                    if truth(
                        _v11 := (
                            binary(">=", get(mapped, 1, False), 0)
                            if truth(
                                _v10 := (
                                    binary(
                                        "<=",
                                        get(mapped, 0, False),
                                        get(layout, "width", False),
                                    )
                                    if truth(
                                        _v9 := binary(">=", get(mapped, 0, False), 0)
                                    )
                                    else _v9
                                )
                            )
                            else _v10
                        )
                    )
                    else _v11
                ),
            )
        update_local(orientation, (orientation := binary("+", orientation, 1)))
    return UNDEFINED


call(
    test,
    "all eight camera transforms preserve page bounds and the intended top-left orientation including mirrors",
    _fn5,
)


@async_function
async def _fn12(*_extra):
    for _item13 in iterable(array([1, 3, 6, 8])):
        orientation = _item13
        original = call(exif, orientation)
        snapshot = call(get(Buffer, "from", False), original)
        result = await resolve(call(validateImportedPages, original, "image/jpeg"))
        document = await resolve(
            call(get(PDFDocument, "load", False), get(result, "bytes", False))
        )
        call(
            get(js_assert, "deepEqual", False),
            call(
                get(
                    get(call(get(document, "getPages", False)), 0, False),
                    "getSize",
                    False,
                )
            ),
            (
                obj({"width": 400}, {"height": 300})
                if truth(binary(">=", orientation, 5))
                else obj({"width": 300}, {"height": 400})
            ),
        )
        call(get(js_assert, "equal", False), get(result, "pageCount", False), 1)
        call(get(js_assert, "deepEqual", False), original, snapshot)
    return UNDEFINED


call(
    test,
    "actual camera JPEG-to-PDF conversion swaps rotated page dimensions without changing the source bytes",
    _fn12,
)
