package net.talmonlab.nordlive;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.app.NotificationManager;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import androidx.webkit.WebViewAssetLoader;
import java.util.ArrayList;
import org.json.JSONObject;

/** Nord Live: the talmonlab web app, full screen, screen always on; a copy inside the app is used when the site cannot load. */
public class MainActivity extends Activity {
  static final String SITE = "https://talmonlab.bgu.ac.il/demos/nordlive/";
  static final String LOCAL = "https://appassets.androidplatform.net/assets/www/index.html";
  WebView web;
  boolean usedLocal = false;
  PermissionRequest pending;
  android.webkit.ValueCallback<Uri[]> fileCb;

  @Override protected void onActivityResult(int code, int result, Intent data) {
    if (code == 8 && fileCb != null) { fileCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result, data)); fileCb = null; }
    else super.onActivityResult(code, result, data);
  }

  @Override public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
    if (code == 9) {                                         // the microphone, for speaking to the Nord
      if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) startListening(speechLang);
      else heardError("The microphone was not allowed. Allow it for this app.");
      return;
    }
    if (pending == null) return;
    boolean ok = true; for (int g : res) ok &= g == PackageManager.PERMISSION_GRANTED;
    if (ok) pending.grant(pending.getResources()); else pending.deny();
    pending = null;
  }

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    web = new WebView(this);
    setContentView(web);
    immersive();

    WebSettings s = web.getSettings();
    s.setJavaScriptEnabled(true);
    s.setDomStorageEnabled(true);
    s.setDatabaseEnabled(true);
    s.setMediaPlaybackRequiresUserGesture(false);
    s.setTextZoom(100);

    final WebViewAssetLoader assets = new WebViewAssetLoader.Builder()
        .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this)).build();

    web.setWebViewClient(new WebViewClient() {
      @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
        return assets.shouldInterceptRequest(r.getUrl());
      }
      @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
        if (r.isForMainFrame() && !usedLocal) { usedLocal = true; v.loadUrl(LOCAL); }
      }
    });
    web.setWebChromeClient(new WebChromeClient() {
      @Override public boolean onShowFileChooser(WebView v, android.webkit.ValueCallback<Uri[]> cb, FileChooserParams p) {
        if (fileCb != null) fileCb.onReceiveValue(null);       // a sound file for the FX pads
        fileCb = cb;
        try { startActivityForResult(p.createIntent(), 8); } catch (Exception e) { fileCb = null; return false; }
        return true;
      }
      @Override public void onPermissionRequest(final PermissionRequest r) {
        runOnUiThread(() -> {                               // Web MIDI, camera (theremin), microphone (blow)
          java.util.ArrayList<String> need = new java.util.ArrayList<>();
          for (String res : r.getResources()) {
            if (res.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE) && checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) need.add(Manifest.permission.CAMERA);
            if (res.equals(PermissionRequest.RESOURCE_AUDIO_CAPTURE) && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) need.add(Manifest.permission.RECORD_AUDIO);
          }
          if (need.isEmpty()) { r.grant(r.getResources()); return; }
          pending = r; requestPermissions(need.toArray(new String[0]), 7);
        });
      }
    });
    web.addJavascriptInterface(new Bridge(), "NordLiveApp");
    if (b != null) web.restoreState(b); else web.loadUrl(SITE);
  }

  void immersive() {
    if (android.os.Build.VERSION.SDK_INT >= 30) {
      getWindow().setDecorFitsSystemWindows(false);
      WindowInsetsController c = getWindow().getInsetsController();
      if (c != null) {
        c.hide(WindowInsets.Type.statusBars() | WindowInsets.Type.navigationBars());
        c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
      }
    } else {
      getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
          | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
          | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
    }
  }
  @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) immersive(); }
  @Override protected void onSaveInstanceState(Bundle o) { super.onSaveInstanceState(o); web.saveState(o); }
  @Override public void onBackPressed() { if (web.canGoBack()) web.goBack(); else super.onBackPressed(); }

  // ---- speech to text, by the phone's own recognizer; the page gets nordHeard(text, final) or nordHeardError(message) ----
  SpeechRecognizer speech;
  String speechLang = "en-US";
  void js(String call) { web.evaluateJavascript(call, null); }
  void heardError(String m) { js("window.nordHeardError && nordHeardError(" + JSONObject.quote(m) + ")"); }
  void startListening(String lang) {
    speechLang = lang;
    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
      requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 9); return;
    }
    if (!SpeechRecognizer.isRecognitionAvailable(this)) { heardError("This phone has no speech recognition. You can type."); return; }
    if (speech != null) speech.destroy();
    speech = SpeechRecognizer.createSpeechRecognizer(this);
    speech.setRecognitionListener(new RecognitionListener() {
      void pass(Bundle b, boolean last) {
        ArrayList<String> r = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        String t = r == null || r.isEmpty() ? "" : r.get(0);
        if (last || !t.isEmpty()) js("window.nordHeard && nordHeard(" + JSONObject.quote(t) + "," + last + ")");
      }
      @Override public void onResults(Bundle b) { pass(b, true); }
      @Override public void onPartialResults(Bundle b) { pass(b, false); }
      @Override public void onError(int e) {
        heardError(e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT ? "I heard nothing."
            : e == SpeechRecognizer.ERROR_NETWORK || e == SpeechRecognizer.ERROR_NETWORK_TIMEOUT ? "Voice needs a connection. You can type."
            : "Voice did not work (" + e + "). You can type.");
      }
      @Override public void onReadyForSpeech(Bundle b) {}
      @Override public void onBeginningOfSpeech() {}
      @Override public void onRmsChanged(float v) {}
      @Override public void onBufferReceived(byte[] b) {}
      @Override public void onEndOfSpeech() {}
      @Override public void onEvent(int t, Bundle b) {}
    });
    speech.startListening(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        .putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang)
        .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true));
  }
  @Override protected void onDestroy() { if (speech != null) speech.destroy(); super.onDestroy(); }

  /** Called from the page as window.NordLiveApp */
  class Bridge {
    @JavascriptInterface public void listen(String lang) { runOnUiThread(() -> startListening(lang)); }
    @JavascriptInterface public void stopListening() { runOnUiThread(() -> { if (speech != null) speech.cancel(); }); }
    @JavascriptInterface public boolean dndOn() {
      NotificationManager n = getSystemService(NotificationManager.class);
      return n.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL;
    }
    @JavascriptInterface public void setDnd(boolean on) {
      NotificationManager n = getSystemService(NotificationManager.class);
      if (!n.isNotificationPolicyAccessGranted()) {          // first time: Android asks the user to allow it
        startActivity(new Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS));
        return;
      }
      n.setInterruptionFilter(on ? NotificationManager.INTERRUPTION_FILTER_ALARMS : NotificationManager.INTERRUPTION_FILTER_ALL);
    }
    @JavascriptInterface public void flightSettings() {
      startActivity(new Intent(Settings.ACTION_AIRPLANE_MODE_SETTINGS));
    }
    @JavascriptInterface public String version() { return BuildConfig.VERSION_NAME; }
    @JavascriptInterface public int versionCode() { return BuildConfig.VERSION_CODE; }
    @JavascriptInterface public void openUrl(String url) {            // e.g. the new APK: the browser downloads it
      startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
    }
    @JavascriptInterface public void appSettings() {                  // to allow the microphone or camera by hand
      startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
    }
  }
}
