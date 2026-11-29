package cn.catalyst.water;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.widget.*;
import android.view.*;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.UUID;

public class MainActivity extends Activity {
    private WebView web;
    private String origin, token, pendingUrl, pendingName;
    private boolean busy=false;
    private File dataDir;
    private static final int EXPORT=31, IMPORT=32;
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        TextView loading=new TextView(this);loading.setText("水研\n正在打开离线市场数据库…");loading.setTextSize(20);loading.setGravity(Gravity.CENTER);setContentView(loading);
        dataDir=new File(getFilesDir(),"market");dataDir.mkdirs();
        new Thread(()->{
            try{
                File db=new File(dataDir,"catalyst-117.sqlite");
                if(!db.exists()) copyAsset("catalyst.sqlite",db);
                copyAsset("workbench.html",new File(dataDir,"workbench.html"));
                if(!Python.isStarted())Python.start(new AndroidPlatform(this));
                token=UUID.randomUUID().toString()+UUID.randomUUID();
                int port=Python.getInstance().getModule("mobile_server").callAttr("start",dataDir.getAbsolutePath(),token).toInt();
                origin="http://127.0.0.1:"+port;
                runOnUiThread(this::openWeb);
            }catch(Exception e){runOnUiThread(()->loading.setText("启动失败："+e.getMessage()));}
        }).start();
    }
    private void copyAsset(String name,File dest)throws IOException{
        try(InputStream in=getAssets().open(name);OutputStream out=new FileOutputStream(dest)){transfer(in,out);}
    }
    private static void transfer(InputStream in,OutputStream out)throws IOException{byte[] buf=new byte[32768];int n;while((n=in.read(buf))!=-1)out.write(buf,0,n);}
    private boolean local(String url){return url!=null&&(url.equals(origin)||url.startsWith(origin+"/")||url.startsWith(origin+"?"));}
    private void openWeb(){
        web=new WebView(this);web.setBackgroundColor(0xfff4f6f5);
        WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setSupportZoom(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        CookieManager.getInstance().setAcceptCookie(true);CookieManager.getInstance().setCookie(origin,"water_session="+token+"; Path=/; HttpOnly; SameSite=Strict");
        web.addJavascriptInterface(new Bridge(),"WaterAndroid");
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest request){return navigate(request.getUrl().toString());}
            @Override public WebResourceResponse shouldInterceptRequest(WebView view,WebResourceRequest request){
                if(!local(request.getUrl().toString()))return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
                return null;
            }
        });
        web.setWebChromeClient(new WebChromeClient());
        web.setDownloadListener((url,ua,disposition,mime,length)->{
            if(local(url))chooseExport(url,URLUtil.guessFileName(url,disposition,mime),mime);
        });
        setContentView(web);web.loadUrl(origin+"/");
    }
    private boolean navigate(String url){
        if(local(url))return false;
        if(url.startsWith("https://")||url.startsWith("http://")||url.startsWith("mailto:")||url.startsWith("tel:")){
            try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception e){Toast.makeText(this,"没有可用应用",Toast.LENGTH_SHORT).show();}
        }return true;
    }
    public class Bridge {
        @JavascriptInterface public void exportFile(String path,String name){runOnUiThread(()->{if(path.startsWith("/")&&!path.startsWith("//"))chooseExport(origin+path,name,"application/octet-stream");});}
        @JavascriptInterface public void backup(){runOnUiThread(()->chooseExport(origin+"/mobile/backup","水研-私有工作区.sqlite","application/octet-stream"));}
        @JavascriptInterface public void restore(){runOnUiThread(()->new AlertDialog.Builder(MainActivity.this).setTitle("导入私有工作区").setMessage("将替换本机项目、技术、客户跟进等内部数据。当前工作区会先在应用内备份。").setNegativeButton("取消",null).setPositiveButton("选择文件",(d,w)->{
            Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType("*/*");i.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,IMPORT);
        }).show());}
        @JavascriptInterface public void source(String url){runOnUiThread(()->navigate(url));}
    }
    private void chooseExport(String url,String name,String mime){
        if(busy||!local(url))return;
        pendingUrl=url;pendingName=name;busy=true;
        Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType(mime==null?"application/octet-stream":mime);i.putExtra(Intent.EXTRA_TITLE,name);startActivityForResult(i,EXPORT);
    }
    @Override protected void onActivityResult(int req,int result,Intent data){
        super.onActivityResult(req,result,data);
        if(result!=RESULT_OK||data==null){busy=false;return;}
        Uri uri=data.getData();
        if(req==EXPORT){String url=pendingUrl;new Thread(()->{
            try{HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection();c.setRequestProperty("Cookie","water_session="+token);c.setConnectTimeout(15000);c.setReadTimeout(120000);
                try(InputStream in=c.getInputStream();OutputStream out=getContentResolver().openOutputStream(uri)){transfer(in,out);}
                c.disconnect();runOnUiThread(()->Toast.makeText(this,"已保存文件",Toast.LENGTH_SHORT).show());
            }catch(Exception e){runOnUiThread(()->Toast.makeText(this,"保存失败："+e.getMessage(),Toast.LENGTH_LONG).show());}finally{busy=false;}
        }).start();}
        if(req==IMPORT){new Thread(()->{
            File f=new File(getCacheDir(),"import.sqlite");
            try{try(InputStream in=getContentResolver().openInputStream(uri);OutputStream out=new FileOutputStream(f)){transfer(in,out);}
                Python.getInstance().getModule("mobile_server").callAttr("restore",f.getAbsolutePath());
                runOnUiThread(()->{Toast.makeText(this,"工作区已导入",Toast.LENGTH_SHORT).show();web.reload();});
            }catch(Exception e){runOnUiThread(()->new AlertDialog.Builder(this).setTitle("导入失败").setMessage(e.getMessage()).setPositiveButton("确定",null).show());}finally{f.delete();}
        }).start();}
    }
    @Override public void onBackPressed(){
        if(web==null){super.onBackPressed();return;}
        web.evaluateJavascript("window.mobileBack ? mobileBack() : false",value->{if("false".equals(value))super.onBackPressed();});
    }
}
