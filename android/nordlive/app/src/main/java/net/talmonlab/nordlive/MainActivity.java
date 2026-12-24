package net.talmonlab.nordlive;

import android.Manifest;
import android.app.Activity;
import android.annotation.SuppressLint;
import android.hardware.usb.UsbManager;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import java.io.IOException;
import java.util.Arrays;
import org.json.JSONArray;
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

  // ---- speech to text, by the phone's own recognizer; the page gets nordHeard(text, final, other readings) or nordHeardError(message) ----
  // With a cable in, the app records you itself (Android may listen to the MIDI cable instead) and keeps the recording:
  // when the recognizer fails, which it often does then (7 nothing matched, 11 its service died), a fresh one gets the same recording.
  static final int TRIES = 3;
  final Handler main = new Handler(Looper.getMainLooper());
  SpeechRecognizer speech;
  Take take;                                                 // what you said, while the app itself records
  Feeder feeder;
  int session = 0;                                           // answers of an earlier attempt are ignored
  String best = "", failed = "", speechLang = "en-US";       // the longest words shown so far; the errors so far
  long startedAt;

  /** Something is on the USB port. */
  boolean usbAttached() {
    UsbManager u = getSystemService(UsbManager.class);
    if (u != null && !u.getDeviceList().isEmpty()) return true;
    for (AudioDeviceInfo d : getSystemService(AudioManager.class).getDevices(AudioManager.GET_DEVICES_INPUTS))
      if (d.getType() == AudioDeviceInfo.TYPE_USB_DEVICE || d.getType() == AudioDeviceInfo.TYPE_USB_HEADSET) return true;
    return false;
  }

  /** Records from the phone's built-in microphone. Ends after a pause, or after 9 seconds. */
  class Take extends Thread {
    final Sound sound = new Sound();
    final AudioRecord rec;
    volatile boolean on = true;
    volatile String using = "?";
    @SuppressLint("MissingPermission") Take() throws IOException {
      int size = Math.max(AudioRecord.getMinBufferSize(Sound.RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), 6400);
      rec = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, Sound.RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size * 2);
      if (rec.getState() != AudioRecord.STATE_INITIALIZED) { rec.release(); throw new IOException("microphone busy"); }
      for (AudioDeviceInfo d : getSystemService(AudioManager.class).getDevices(AudioManager.GET_DEVICES_INPUTS))
        if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_MIC) { rec.setPreferredDevice(d); break; }
    }
    @Override public void run() {
      byte[] b = new byte[Sound.STEP];                       // 0.1 second
      try {
        rec.startRecording();
        Pause pause = new Pause();
        for (int i = 0; on && i < 90; i++) {
          int n = rec.read(b, 0, b.length); if (n <= 0) break;
          sound.add(b, n);
          if (i == 2) { AudioDeviceInfo d = rec.getRoutedDevice(); using = d == null ? "?" : d.getType() == AudioDeviceInfo.TYPE_BUILTIN_MIC ? "phone" : String.valueOf(d.getProductName()); }
          if (pause.after(b, n)) break;                      // you spoke, then stopped
        }
        rec.stop();
      } catch (IllegalStateException e) { /* the microphone did not start */ }
      rec.release(); sound.end();
    }
  }

  void js(String call) { web.evaluateJavascript(call, null); }
  void heardError(String m) { js("window.nordHeardError && nordHeardError(" + JSONObject.quote(m) + ")"); }
  void heard(String t, boolean last, ArrayList<String> all) {
    js("window.nordHeard && nordHeard(" + JSONObject.quote(t) + "," + last + "," + (all == null ? "[]" : new JSONArray(all).toString()) + ")");
  }
  void closeSpeech() {                                       // ends the current attempt; the recording stays
    session++;
    if (feeder != null) { feeder.close(); feeder = null; }
    if (speech != null) { speech.destroy(); speech = null; }
  }
  void endTake() { if (take != null) { take.on = false; take.sound.end(); take = null; } }
  void finish(String t, ArrayList<String> all) { closeSpeech(); endTake(); heard(t, true, all); }

  void startListening(String lang) {
    speechLang = lang;
    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
      requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 9); return;
    }
    if (!SpeechRecognizer.isRecognitionAvailable(this)) { heardError("This phone has no speech recognition. You can type."); return; }
    closeSpeech(); endTake(); best = ""; failed = "";
    if (Build.VERSION.SDK_INT >= 33 && usbAttached()) try { take = new Take(); take.start(); } catch (Exception e) { take = null; }
    attempt(1);
  }

  void attempt(final int n) {
    closeSpeech();
    final int me = session; final Take t = take; startedAt = SystemClock.elapsedRealtime();
    // the last try is with the recognizer that lives on the phone, when there is one
    boolean local = n == TRIES && Build.VERSION.SDK_INT >= 33 && SpeechRecognizer.isOnDeviceRecognitionAvailable(this);
    speech = local ? SpeechRecognizer.createOnDeviceSpeechRecognizer(this) : SpeechRecognizer.createSpeechRecognizer(this);
    speech.setRecognitionListener(new RecognitionListener() {
      ArrayList<String> words(Bundle b) { ArrayList<String> r = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION); return r == null ? new ArrayList<>() : r; }
      @Override public void onResults(Bundle b) {
        if (me != session) return;
        ArrayList<String> r = words(b);
        if (r.isEmpty() || r.get(0).trim().isEmpty()) problem(n, SpeechRecognizer.ERROR_NO_MATCH); else finish(r.get(0), r);
      }
      @Override public void onPartialResults(Bundle b) {
        if (me != session) return;
        ArrayList<String> r = words(b); if (r.isEmpty() || r.get(0).trim().isEmpty()) return;
        if (r.get(0).length() >= best.length()) best = r.get(0);
        heard(best, false, null);
      }
      @Override public void onError(int e) { if (me == session) problem(n, e); }
      @Override public void onReadyForSpeech(Bundle b) {}
      @Override public void onBeginningOfSpeech() {}
      @Override public void onRmsChanged(float v) {}
      @Override public void onBufferReceived(byte[] b) {}
      @Override public void onEndOfSpeech() {}
      @Override public void onEvent(int t, Bundle b) {}
    });
    Intent ask = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        .putExtra(RecognizerIntent.EXTRA_LANGUAGE, speechLang)
        .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 5)
        .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
    if (Build.VERSION.SDK_INT >= 33) ask.putStringArrayListExtra(RecognizerIntent.EXTRA_BIASING_STRINGS, new ArrayList<>(Arrays.asList(
        "delay", "distortion", "reverb", "split", "wurli", "clav", "organ", "strings", "drone", "rotor", "blues in F")));
    if (t != null) {
      try { feeder = new Feeder(t.sound); } catch (IOException e) { problem(n, SpeechRecognizer.ERROR_AUDIO); return; }
      ask.putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE, feeder.readEnd)
          .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT, 1)
          .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING, AudioFormat.ENCODING_PCM_16BIT)
          .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE, Sound.RATE);
      feeder.start();
      watch(n, me, t);
    }
    speech.startListening(ask);
  }
  /** A recognizer that got all of the recording and stays silent for 5 seconds has failed too. */
  void watch(int n, int me, Take t) {
    main.postDelayed(() -> { if (me != session) return; if (t.sound.ended()) main.postDelayed(() -> { if (me == session) problem(n, 0); }, 5000); else watch(n, me, t); }, 300);
  }

  void problem(int n, int e) {
    long ran = SystemClock.elapsedRealtime() - startedAt;
    closeSpeech(); failed += (failed.isEmpty() ? "" : ", ") + e;
    if (e == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) { endTake(); heardError("The microphone was not allowed. Allow it for this app."); return; }
    boolean spokenOut = take == null || take.sound.ended();
    if (!best.isEmpty() && spokenOut) { finish(best, null); return; }            // it showed the words before it failed: these are the words
    // with our own recording: the same words again, to a fresh recognizer. Without: only when it died or gave up at once, as you still have to speak
    boolean again = n < TRIES && (take != null || e == SpeechRecognizer.ERROR_SERVER_DISCONNECTED || e == SpeechRecognizer.ERROR_RECOGNIZER_BUSY || e == SpeechRecognizer.ERROR_CLIENT || ran < 1200);
    if (again) { final int me = session; main.postDelayed(() -> { if (me == session) attempt(n + 1); }, 250); return; }
    if (!best.isEmpty()) { finish(best, null); return; }
    String mic = take != null ? take.using + " microphone, " : ""; endTake();
    if (e == SpeechRecognizer.ERROR_NETWORK || e == SpeechRecognizer.ERROR_NETWORK_TIMEOUT) heardError("Voice needs a connection. You can type.");
    else heardError((e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT ? "I heard nothing" : "Voice did not work") + " (" + failed + "; " + mic + "Android " + Build.VERSION.RELEASE + ").");
  }
  @Override protected void onDestroy() { closeSpeech(); endTake(); super.onDestroy(); }

  /** Called from the page as window.NordLiveApp */
  class Bridge {
    @JavascriptInterface public void listen(String lang) { runOnUiThread(() -> startListening(lang)); }
    @JavascriptInterface public void stopListening() { runOnUiThread(() -> { if (take != null) take.on = false; else if (speech != null) speech.stopListening(); }); }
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
