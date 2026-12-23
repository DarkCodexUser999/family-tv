package app.firetvremote.launcher.lan;

import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import javax.net.ssl.*;

/** Emits sanitized real HTTPS responses. The image processor is a host file-copy fake. */
public final class ContractTransportTest {
    private static Transport server;
    private static SSLContext tls;
    private static Path output;
    private static final StringBuilder samples=new StringBuilder("[");
    private static int count;
    private static String auth,other;
    private static final byte[] EMPTY=new byte[0];
    private static String request(String name,String route,String method,String path,String headers,byte[] body,int expected)throws Exception{
        String reply;
        try(SSLSocket socket=(SSLSocket)tls.getSocketFactory().createSocket("127.0.0.1",server.getListeningPort())){
            socket.setSoTimeout(4000);socket.startHandshake();OutputStream out=socket.getOutputStream();
            out.write((method+" "+path+" HTTP/1.1\r\nHost: 127.0.0.1:"+server.getListeningPort()+"\r\n"+headers+"Content-Length: "+body.length+"\r\n\r\n").getBytes("US-ASCII"));
            out.write(body);out.flush();ByteArrayOutputStream bytes=new ByteArrayOutputStream();byte[] block=new byte[4096];int n;
            while((n=socket.getInputStream().read(block))!=-1)bytes.write(block,0,n);
            reply=bytes.toString("UTF-8");
        }
        if(!reply.startsWith("HTTP/1.1 "+expected+" "))throw new AssertionError(name+" unexpected HTTP status "+reply.split("\r\n")[0]);
        if(!reply.contains("Cache-Control: no-store")&&!reply.contains("Cache-control: no-store"))throw new AssertionError("Response must not be cached");
        String json=reply.substring(reply.indexOf("\r\n\r\n")+4);
        Files.write(output.resolve(name+".json"),json.getBytes("UTF-8"));
        if(count++>0)samples.append(',');
        samples.append("{\"file\":\"").append(name).append(".json\",\"route\":\"").append(route)
            .append("\",\"method\":\"").append(method.toLowerCase(Locale.ROOT)).append("\",\"status\":\"").append(expected).append("\"}");
        return json;
    }
    private static String json(String name,String route,String method,String path,String headers,String body,int status)throws Exception{
        return request(name,route,method,path,headers+"Content-Type: application/json\r\n",body.getBytes("UTF-8"),status);
    }
    private static String empty(String name,String route,String method,String path,String headers,int status)throws Exception{
        return request(name,route,method,path,headers,EMPTY,status);
    }
    private static RowsEndpoint.Disk disk(){return new RowsEndpoint.Disk(){private String saved;public String read(){return saved;}public void write(String value){saved=value;}};}
    private static String receipt(String json,String field){return json.split("\""+field+"\":\"")[1].split("\"")[0];}
    public static void main(String[] args)throws Exception{
        output=Paths.get(args[1]);Files.createDirectories(output);
        KeyStore keys=KeyStore.getInstance("PKCS12");try(InputStream in=new FileInputStream(args[0])){keys.load(in,"test-only".toCharArray());}
        KeyManagerFactory km=KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());km.init(keys,"test-only".toCharArray());
        TrustManagerFactory tm=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());tm.init(keys);
        tls=SSLContext.getInstance("TLSv1.2");tls.init(km.getKeyManagers(),tm.getTrustManagers(),null);
        PairingStore phones=new PairingStore(new PairingStore.Disk(){public Map<String,String> load(){return new HashMap<>();}public boolean save(Map<String,String> values){return true;}});
        String token=String.join("",Collections.nCopies(64,"c")),second=String.join("",Collections.nCopies(64,"d"));
        phones.add("11111111111111111111111111111111",token);phones.add("22222222222222222222222222222222",second);
        auth="Authorization: Bearer "+token+"\r\n";other="Authorization: Bearer "+second+"\r\n";
        LauncherBridge bridge=new LauncherBridge();
        bridge.management=new AppsEndpoint(1,Arrays.asList(new AppsEndpoint.App("tv.youtube","YouTube",null),new AppsEndpoint.App("tv.prime","Prime",null)));
        bridge.apps=bridge.management;
        bridge.rows=new RowsEndpoint(disk(),new RowsEndpoint.State(7,Arrays.asList(Arrays.asList("tv.youtube","tv.prime"))));
        bridge.hidden=new HiddenEndpoint(disk(),Collections.emptySet());
        boolean[] enabled={false};
        bridge.provider=new ProviderSettingsEndpoint(new ProviderSettingsEndpoint.Store(){public boolean enabled(){return enabled[0];}public boolean save(boolean value){enabled[0]=value;return true;}});
        Path media=Files.createTempDirectory(output,"media-");
        bridge.artwork=new MediaJobs(media.toFile(),(input,result,kind,x,y)->Files.copy(input.toPath(),result.toPath(),StandardCopyOption.REPLACE_EXISTING),pkg->{});
        server=new Transport(InetAddress.getByName("127.0.0.1"),tls.getServerSocketFactory(),"contract-test",true);server.pairingForTest(phones,null);server.enableEvents(bridge);
        try{
            server.open();
            empty("status-unauthorized","/v1/status","GET","/v1/status","",401);
            empty("info","/v1/info","GET","/v1/info","",200);
            empty("status","/v1/status","GET","/v1/status",auth,200);
            empty("rows","/v1/rows","GET","/v1/rows",auth,200);
            String rows="{\"apiVersion\":1,\"revision\":7,\"rows\":[{\"packages\":[\"tv.youtube\"]}]}";
            json("rows-replaced","/v1/rows","PUT","/v1/rows",auth+"If-Match: \"7\"\r\n",rows,200);
            json("rows-conflict","/v1/rows","PUT","/v1/rows",auth+"If-Match: \"7\"\r\n",rows,409);
            json("rows-missing-match","/v1/rows","PUT","/v1/rows",auth,rows,400);
            empty("hidden","/v1/hidden","GET","/v1/hidden",auth,200);
            String hidden="{\"apiVersion\":1,\"revision\":0,\"packages\":[\"tv.prime\"]}";
            json("hidden-replaced","/v1/hidden","PUT","/v1/hidden",auth+"If-Match: \"0\"\r\n",hidden,200);
            json("hidden-conflict","/v1/hidden","PUT","/v1/hidden",auth+"If-Match: \"0\"\r\n",hidden,409);
            empty("apps-visible","/v1/apps","GET","/v1/apps",auth,200);
            empty("apps-managed","/v1/hidden/apps","GET","/v1/hidden/apps",auth,200);
            empty("apps-invalid-query","/v1/apps","GET","/v1/apps?limit=2&cursor=1_0",auth,400);
            empty("job-disabled","/v1/provider/refresh/{package}","POST","/v1/provider/refresh/tv.youtube",auth,409);
            empty("provider-enabled","/v1/provider/enable","POST","/v1/provider/enable",auth,200);
            empty("job-idle","/v1/provider/refresh","GET","/v1/provider/refresh",auth,200);
            String path="/v1/provider/refresh/tv.youtube",route="/v1/provider/refresh/{package}",transition="/v1/provider/refresh/{package}/{transition}";
            String pending=empty("job-pending",route,"POST",path,auth,200),job=receipt(pending,"jobId");
            empty("job-coalesced",route,"POST",path,other,200);
            empty("job-running",transition,"POST",path+"/claim",auth+"X-Job-Id: "+job+"\r\n",200);
            empty("job-other-owner",transition,"POST",path+"/complete",other+"X-Job-Id: "+job+"\r\n",409);
            empty("job-complete",transition,"POST",path+"/complete",auth+"X-Job-Id: "+job+"\r\n",200);
            for(String state:Arrays.asList("canceled","error")){
                job=receipt(empty("job-restart-"+state,route,"POST",path,auth,200),"jobId");
                empty("job-claim-"+state,transition,"POST",path+"/claim",auth+"X-Job-Id: "+job+"\r\n",200);
                empty("job-"+state,transition,"POST",path+"/"+state,auth+"X-Job-Id: "+job+"\r\n",200);
            }
            empty("provider-disabled","/v1/provider/disable","POST","/v1/provider/disable",auth,200);
            String art="/v1/artwork/tv.youtube/backdrop",artRoute="/v1/artwork/{package}/{kind}";
            byte[] image=Base64.getDecoder().decode("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAC0lEQVR4XmNgQAYAAA4AAdXbrS0AAAAASUVORK5CYII=");
            String upload=receipt(request("artwork-stage",artRoute,"PUT",art,auth+"Content-Type: image/png\r\n",image,200),"uploadId");
            empty("artwork-other-owner",artRoute+"/commit","POST",art+"/commit",other+"X-Upload-Id: "+upload+"\r\n",400);
            empty("artwork-commit",artRoute+"/commit","POST",art+"/commit",auth+"X-Upload-Id: "+upload+"\r\n",200);
            empty("artwork-reset",artRoute,"DELETE",art,auth,200);
            upload=receipt(request("artwork-stage-cancel",artRoute,"PUT",art,auth+"Content-Type: image/png\r\n",image,200),"uploadId");
            empty("artwork-cancel",artRoute+"/cancel","POST",art+"/cancel",auth+"X-Upload-Id: "+upload+"\r\n",200);
            empty("artwork-cancel-idempotent",artRoute+"/cancel","POST",art+"/cancel",auth,200);
            empty("artwork-stale-receipt",artRoute+"/commit","POST",art+"/commit",auth+"X-Upload-Id: "+upload+"\r\n",400);
            request("artwork-invalid-crop",artRoute,"PUT",art,auth+"Content-Type: image/png\r\nX-Crop-X: 1001\r\n",image,400);
            empty("events-bad-upgrade","/v1/events","GET","/v1/events",auth,400);
            phones.revokeAll();
            empty("provider-revoked","/v1/provider/enable","POST","/v1/provider/enable",auth,401);
            Files.write(output.resolve("manifest.json"),samples.append(']').toString().getBytes("UTF-8"));
            System.out.println("PASS: "+count+" real TLS HTTP responses emitted for contract validation (host storage/image processor fakes)");
        }finally{server.stop();try(java.util.stream.Stream<Path> paths=Files.walk(media)){paths.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(IOException ignored){}});}}
    }
}
