package app.portly;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.*;
import android.content.Intent;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;

public class Main extends Activity {
    private WebView view;
    public void onCreate(Bundle state) {
        super.onCreate(state);
        view = new WebView(this);
        setContentView(view);
        view.setBackgroundColor(0xff090e19);
        view.getSettings().setJavaScriptEnabled(true);
        view.getSettings().setAllowFileAccess(false);
        view.setWebViewClient(new WebViewClient(){
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req){
                if ("http".equals(req.getUrl().getScheme()) || "https".equals(req.getUrl().getScheme()))
                    startActivity(new Intent(Intent.ACTION_VIEW,req.getUrl()));
                return true;
            }
        });
        new Thread(() -> {
            if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
            String url = Python.getInstance().getModule("portly").callAttr("start",getFilesDir().getPath()).toString();
            runOnUiThread(() -> view.loadUrl(url));
        }).start();
    }
}
