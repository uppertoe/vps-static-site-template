// Which pages the service worker handles. layouts/home.serviceworker.js
// includes this file, and testdata/sw/ tests it with Node.
//
// Each entry in allowed is a path that starts and ends with a slash. '/'
// matches the home page only. Any other entry matches itself, the same path
// without its final slash, and every path beneath it, so '/x/' matches
// '/x/y/' but not '/xy/'. A path that no
// entry matches is left to the network and never saved, which keeps the
// pages of an app or an API served beside the site out of the saved copies.
function offlinePath(path, allowed) {
  for (const entry of allowed) {
    if (entry === '/') {
      if (path === '/' || path === '/index.html') return true;
      continue;
    }
    const bare = entry.replace(/\/+$/, '');
    if (!bare) continue;
    if (path === bare || path.startsWith(bare + '/')) return true;
  }
  return false;
}

if (typeof module !== 'undefined' && module.exports) module.exports = { offlinePath };
