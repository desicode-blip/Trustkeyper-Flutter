// On a phone, go straight to its own store. Kept out of the page so a strict content policy allows it.
const ua = navigator.userAgent;
const os = /android/i.test(ua) ? 'android' : /iphone|ipad|ipod/i.test(ua) ? 'ios' : '';
const store = os && document.querySelector(`[data-store="${os}"]`);
if (store) location.replace(store.href);
