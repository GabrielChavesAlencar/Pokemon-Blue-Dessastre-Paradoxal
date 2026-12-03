using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

[assembly: AssemblyTitle("Blue MapID Lab Setup")]
[assembly: AssemblyProduct("Blue MapID Lab")]
[assembly: AssemblyDescription("Isolated experimental Windows setup for Blue MapID Lab")]

internal static class BlueMapIDLabSetup
{
    private const string Owner = "blue-mapid-lab-setup-cache-v1";
    private const string OwnerFile = ".blue-mapid-setup-owner";

    private static void Need(bool ok, string reason)
    {
        if (!ok) throw new InvalidOperationException(reason);
    }

    private static string Hash(string file)
    {
        using (var sha = SHA256.Create())
        using (var data = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read))
            return BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant();
    }

    private static void OrdinaryPath(string path)
    {
        for (string p = Path.GetFullPath(path); p != null; p = Path.GetDirectoryName(p))
        {
            try
            {
                Need((File.GetAttributes(p) & FileAttributes.ReparsePoint) == 0,
                     "Caminho redirecionado recusado.");
            }
            catch (FileNotFoundException) {}
            catch (DirectoryNotFoundException) {}
        }
    }

    private static string OwnedCache()
    {
        var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        Need(!String.IsNullOrWhiteSpace(local) && Directory.Exists(local),
             "LocalAppData do Windows não encontrado.");
        var cache = Path.Combine(local, "BlueMapIDLabSetupCache");
        var marker = Path.Combine(cache, OwnerFile);
        OrdinaryPath(marker);
        Need(!File.Exists(cache), "Cache do laboratório ocupado por um arquivo.");
        if (!Directory.Exists(cache))
        {
            Directory.CreateDirectory(cache);
            using (var stream = new FileStream(marker, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            using (var writer = new StreamWriter(stream))
                writer.Write(Owner);
        }
        Need(File.Exists(marker) && new FileInfo(marker).Length == Owner.Length &&
             File.ReadAllText(marker) == Owner, "Pasta preexistente não pertence ao laboratório.");
        return cache;
    }

    private sealed class Pin
    {
        public Pin() {}
        public string version { get; set; }
        public string url { get; set; }
        public string sha256 { get; set; }
    }

    private static Dictionary<string, Pin> Pins()
    {
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("blue-mapid-tools.json"))
        {
            Need(stream != null, "Manifesto de dependências ausente.");
            using (var reader = new StreamReader(stream))
                return new JavaScriptSerializer().Deserialize<Dictionary<string, Pin>>(reader.ReadToEnd());
        }
    }

    private static string Acquire(string key, Pin pin, string cache)
    {
        Need(pin != null && Regex.IsMatch(pin.version ?? "", @"\A[0-9]+(?:\.[0-9]+){2,3}\z") &&
             Regex.IsMatch(pin.sha256 ?? "", @"\A[0-9a-f]{64}\z"), "Pin de ferramenta inválido.");
        string[] hosts = key == "python" ? new[] { "www.python.org", "/ftp/python/" } :
                         new[] { "github.com", "/git-for-windows/git/releases/download/" };
        Uri url;
        Need(Uri.TryCreate(pin.url, UriKind.Absolute, out url) && url.Scheme == "https" &&
             url.Host == hosts[0] && url.IsDefaultPort && url.UserInfo.Length == 0 &&
             url.AbsolutePath.StartsWith(hosts[1], StringComparison.Ordinal) &&
             url.AbsolutePath.EndsWith(".zip", StringComparison.Ordinal) &&
             url.Query.Length == 0 && url.Fragment.Length == 0, "Fonte oficial fixada não confere.");
        var dest = Path.Combine(cache, key + "-" + pin.version + "-" + pin.sha256.Substring(0, 12) + ".zip");
        OrdinaryPath(dest);
        if (File.Exists(dest))
        {
            Need(Hash(dest) == pin.sha256, "SHA-256 do cache não confere: " + key);
            return "cache";
        }
        var temp = dest + "." + Guid.NewGuid().ToString("N") + ".part";
        try
        {
            var request = (HttpWebRequest)WebRequest.Create(url);
            request.UserAgent = "BlueMapIDLabSetup/1";
            request.Timeout = 60000;
            request.ReadWriteTimeout = 60000;
            request.MaximumAutomaticRedirections = 5;
            using (var reply = (HttpWebResponse)request.GetResponse())
            using (var input = reply.GetResponseStream())
            using (var file = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                Need(reply.ResponseUri.Scheme == "https" && reply.StatusCode == HttpStatusCode.OK &&
                     reply.ContentLength <= 125829120, "Resposta inesperada da fonte oficial.");
                var buffer = new byte[65536];
                long received = 0;
                int count;
                while ((count = input.Read(buffer, 0, buffer.Length)) != 0)
                {
                    received += count;
                    Need(received <= 125829120, "Arquivo acima do limite da ferramenta.");
                    file.Write(buffer, 0, count);
                }
                Need(received > 0 && (reply.ContentLength < 0 || received == reply.ContentLength),
                     "Download incompleto.");
                file.Flush(true);
            }
            Need(Hash(temp) == pin.sha256, "SHA-256 da fonte não confere: " + key);
            File.Move(temp, dest);
            return "download";
        }
        finally
        {
            if (File.Exists(temp)) File.Delete(temp);
        }
    }

    private static int Main(string[] args)
    {
        try
        {
            Need(Environment.Is64BitOperatingSystem, "Este laboratório requer Windows de 64 bits.");
            Need(args.Length == 1 && args[0] == "--verify-official-tools",
                 "O instalador ainda não contém a receita de montagem; nenhuma instalação foi iniciada.");
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            var manifest = Pins();
            Need(manifest != null && manifest.Count == 2 &&
                 manifest.ContainsKey("python") && manifest.ContainsKey("git"), "Manifesto de ferramentas diferente.");
            string cache = OwnedCache();
            foreach (var key in new[] { "python", "git" })
                Console.WriteLine("MAPID_SETUP_TOOL_VERIFIED " + key + " " + Acquire(key, manifest[key], cache));
            return 0;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine("BLUE_MAPID_SETUP_REFUSED: " + error.Message);
            return 17;
        }
    }
}
