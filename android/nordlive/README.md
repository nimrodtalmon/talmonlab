# Nord Live — Android app

A thin full-screen WebView around https://talmonlab.bgu.ac.il/demos/nordlive/ (screen stays on, Web MIDI allowed, do-not-disturb and flight-mode shortcuts). If the site cannot load, a copy bundled in the app is used.

Build (needs Android SDK 34; the signing key is kept outside the repo):

    cp ../../demos/nordlive/{index.html,manifest.webmanifest,icon-192.png,icon-512.png} app/src/main/assets/www/
    NL_KEYSTORE=/path/nordlive.jks NL_PASS=... gradle assembleRelease

The spoken requests (1.5) need the app itself: Android WebView has no speech recognition, so MainActivity passes the phone's own recognizer to the page.

Output: app/build/outputs/apk/release/app-release.apk → copy to ../../demos/nordlive/nordlive.apk
