using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.ComponentModel;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

[assembly: AssemblyTitle("Blue MapID Lab Setup")]
[assembly: AssemblyProduct("Blue MapID Lab")]
[assembly: AssemblyDescription("Isolated experimental Windows setup for Blue MapID Lab")]

internal static class BlueMapIDLabSetup
{
    private const string Owner = "blue-mapid-lab-setup-cache-v1";
    private static bool ShowProgress;

    private static void Progress(string message)
    {
        if (!ShowProgress) return;
        Console.WriteLine("[MapID Lab] " + message);
        Console.Out.Flush();
    }

    private static bool WaitForStage(Process child, int timeout, string activity)
    {
        if (!ShowProgress || activity == null) return child.WaitForExit(timeout);
        var elapsed = Stopwatch.StartNew();
        while (elapsed.ElapsedMilliseconds < timeout)
        {
            int remaining = (int)(timeout - elapsed.ElapsedMilliseconds);
            if (child.WaitForExit(Math.Min(30000, Math.Max(0, remaining)))) return true;
            if (elapsed.ElapsedMilliseconds < timeout)
                Progress("Aguardando: " + activity + " (" + elapsed.Elapsed.TotalSeconds.ToString("0") + " s).");
        }
        return child.WaitForExit(0);
    }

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

    private static string Acquire(string key, Pin pin, string cache, out string archive)
    {
        Need(pin != null && Regex.IsMatch(pin.version ?? "", @"\A[0-9]+(?:\.[0-9]+){1,3}\z") &&
             Regex.IsMatch(pin.sha256 ?? "", @"\A[0-9a-f]{64}\z"), "Pin de ferramenta inválido.");
        Need(key == "python" || key == "git" || key == "7zip" || key == "7zr", "Ferramenta não reconhecida.");
        string[] hosts = key == "python" ? new[] { "www.python.org", "/ftp/python/" } :
                         key == "git" ? new[] { "github.com", "/git-for-windows/git/releases/download/" } :
                         new[] { "github.com", "/ip7z/7zip/releases/download/" };
        var suffix = key == "7zip" ? ".7z" : key == "7zr" ? ".exe" : ".zip";
        Uri url;
        Need(Uri.TryCreate(pin.url, UriKind.Absolute, out url) && url.Scheme == "https" &&
             url.Host == hosts[0] && url.IsDefaultPort && url.UserInfo.Length == 0 &&
             url.AbsolutePath.StartsWith(hosts[1], StringComparison.Ordinal) &&
             url.AbsolutePath.EndsWith(suffix, StringComparison.Ordinal) &&
             url.Query.Length == 0 && url.Fragment.Length == 0, "Fonte oficial fixada não confere.");
        var dest = Path.Combine(cache, key + "-" + pin.version + "-" + pin.sha256.Substring(0, 12) + suffix);
        archive = dest;
        OrdinaryPath(dest);
        if (File.Exists(dest))
        {
            Progress("Verificando arquivo já baixado: " + key + ".");
            Need(Hash(dest) == pin.sha256, "SHA-256 do cache não confere: " + key);
            return "cache";
        }
        var temp = dest + "." + Guid.NewGuid().ToString("N") + ".part";
        try
        {
            Progress("Baixando ferramenta oficial: " + key + ".");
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
#if MAPID_PHASE3_TEST_FAULTS
                    if (key == "git" && Environment.GetEnvironmentVariable("GITHUB_ACTIONS") == "true" &&
                        Environment.GetEnvironmentVariable("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
                        Environment.GetEnvironmentVariable("GITHUB_REF") == "refs/heads/qa/mapid-windows-phase3" &&
                        Environment.GetEnvironmentVariable("BLUE_MAPID_QA_INTERRUPT_DOWNLOAD") == "git")
                    {
                        Need(received > 0 && (reply.ContentLength < 0 || reply.ContentLength > received), "Download de QA já completo.");
                        Console.WriteLine("MAPID_PHASE3_PARTIAL_DOWNLOAD bytes=" + received);
                        request.Abort();
                        throw new IOException("Download de QA interrompido antes da verificação.");
                    }
#endif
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


    private static void ExtractTool(string archive, Pin pin, string root)
    {
        Need(!Directory.Exists(root) && !File.Exists(root), "Destino de ferramenta ocupado.");
        OrdinaryPath(root);
        Directory.CreateDirectory(root);
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        long total = 0;
        using (var input = new FileStream(archive, FileMode.Open, FileAccess.Read, FileShare.Read))
        using (var sha = SHA256.Create())
        {
            Need(BitConverter.ToString(sha.ComputeHash(input)).Replace("-", "").ToLowerInvariant() ==
                 pin.sha256, "SHA-256 mudou antes da extração.");
            input.Position = 0;
            using (var zip = new ZipArchive(input, ZipArchiveMode.Read))
            {
                Need(zip.Entries.Count <= 15000, "Arquivo de ferramenta com entradas demais.");
                foreach (var entry in zip.Entries)
                {
                    string name = entry.FullName.Replace('\\','/');
                    bool folder = name.EndsWith("/", StringComparison.Ordinal);
                    if (folder) name = name.Substring(0,name.Length-1);
                    foreach (var part in name.Split('/'))
                    {
                        Need(part.Length > 0 && !part.EndsWith(" ", StringComparison.Ordinal) &&
                             !part.EndsWith(".", StringComparison.Ordinal) &&
                             part.IndexOfAny(Path.GetInvalidFileNameChars()) < 0 &&
                             !Regex.IsMatch(part, @"\A(?:CON|PRN|NUL|AUX|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|\z)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant),
                             "Caminho inválido em ferramenta.");
                    }
                    var dest = Path.GetFullPath(Path.Combine(root, name.Replace('/', Path.DirectorySeparatorChar)));
                    Need(dest.StartsWith(root + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) &&
                         seen.Add(dest), "Entrada duplicada ou fora da pasta da ferramenta.");
                    OrdinaryPath(dest);
                    Need(entry.Length >= 0 && entry.Length <= 160L*1024*1024 &&
                         total <= 300L*1024*1024 - entry.Length, "Ferramenta excede limite de extração.");
                    total += entry.Length;
                    if (folder)
                    {
                        Need(entry.Length == 0, "Diretório de ferramenta contém dados.");
                        Directory.CreateDirectory(dest);
                        continue;
                    }
                    Directory.CreateDirectory(Path.GetDirectoryName(dest));
                    using (var source = entry.Open())
                    using (var output = new FileStream(dest, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                    {
                        var buffer = new byte[65536];
                        long written = 0;
                        int n;
                        while ((n = source.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            written += n;
                            Need(written <= entry.Length, "Tamanho descompactado excedido.");
                            output.Write(buffer, 0, n);
                        }
                        Need(written == entry.Length, "Ferramenta descompactada incompleta.");
                    }
                }
            }
        }
    }

    private static void Probe(string exe, string args, string root, string prefix, string part = null)
    {
        OrdinaryPath(exe);
        var start = new ProcessStartInfo(exe, args);
        start.WorkingDirectory = root;
        start.UseShellExecute = false;
        start.RedirectStandardOutput = true;
        start.RedirectStandardError = true;
        start.CreateNoWindow = true;
        foreach (var name in new[] {"PYTHONHOME","PYTHONPATH","GIT_DIR","GIT_WORK_TREE"})
            start.EnvironmentVariables.Remove(name);
        using (var process = Process.Start(start))
        {
            var stdout = process.StandardOutput.ReadToEndAsync();
            var stderr = process.StandardError.ReadToEndAsync();
            if (!process.WaitForExit(30000))
            {
                process.Kill();
                throw new InvalidOperationException("A ferramenta não respondeu a tempo.");
            }
            string detail = stderr.Result;
            var missing = Regex.Match(detail, @"ModuleNotFoundError: No module named '[a-zA-Z0-9_.]+'");
            Need(process.ExitCode == 0 && stdout.Result.TrimStart().StartsWith(prefix, StringComparison.Ordinal)
                 && (part == null || stdout.Result.Contains(part)) && detail.Length == 0, "Falha na sonda " + prefix + " (saída " + process.ExitCode + ")" +
                 (missing.Success ? ": " + missing.Value : "."));
        }
    }



    internal static void EnableLongScratchPaths()
    {
        var type = Type.GetType("System.AppContext");
        var setSwitch = type == null ? null : type.GetMethod("SetSwitch", new[] { typeof(string), typeof(bool) });
        Need(setSwitch != null, ".NET Framework 4.6.2 ou mais recente é necessário.");
        setSwitch.Invoke(null, new object[] {"Switch.System.IO.UseLegacyPathHandling",false});
        setSwitch.Invoke(null, new object[] {"Switch.System.IO.BlockLongPaths",false});
    }

    private static string Extended(string path)
    {
        if (path.StartsWith(@"\\?\", StringComparison.Ordinal)) return path;
        path = Path.GetFullPath(path);
        Need(path.Length >= 3 && Char.IsLetter(path[0]) && path[1] == ':' && path[2] == '\\',
             "Pasta de montagem precisa estar em um disco local.");
        return @"\\?\" + path;
    }

    private static void VerifyLongScratch(string cache)
    {
        var root=Path.Combine(cache,"paths-"+Guid.NewGuid().ToString("N"));
        OrdinaryPath(root);
        Need(!Directory.Exists(root) && !File.Exists(root), "Pasta temporária ocupada.");
        Directory.CreateDirectory(root);
        try
        {
            var dir=Path.Combine(root,"Pasta de teste com espaço e acento ç",new string('x',120),new string('y',120));
            Directory.CreateDirectory(Extended(dir));
            var file=Extended(Path.Combine(dir,"read-only.txt"));
            Need(file.Length > 260, "A sonda precisa de um caminho longo.");
            File.WriteAllText(file,"MapID disposable test");
            File.SetAttributes(file,FileAttributes.ReadOnly);
        }
        finally
        {
            RemoveOwnedScratch(root);
        }
        Need(!Directory.Exists(root), "Pasta temporária não removida.");
        Console.WriteLine("MAPID_SETUP_LONG_SCRATCH_VERIFIED files=1 game_installed=0");
    }

    // Cleanup is operated only on the process-owned, randomly named scratch tree.
    // These Win32 calls accept the extended path even when .NET cached legacy handling.
    private const uint InvalidAttributes = 0xFFFFFFFF;
    private const uint ReadOnlyAttribute = 1, DirectoryAttribute = 16, ReparseAttribute = 1024;
    private const int NoMoreFiles = 18, FileNotFound = 2;

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct ScratchEntry
    {
        public uint Attributes;
        public System.Runtime.InteropServices.ComTypes.FILETIME Created, Accessed, Written;
        public uint SizeHigh, SizeLow, Reserved0, Reserved1;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Name;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 14)] public string ShortName;
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    private static extern uint GetFileAttributesW(string path);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    private static extern bool SetFileAttributesW(string path, uint attributes);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    private static extern IntPtr FindFirstFileW(string pattern, out ScratchEntry entry);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    private static extern bool FindNextFileW(IntPtr handle, out ScratchEntry entry);
    [DllImport("kernel32.dll", ExactSpelling = true, SetLastError = true)]
    private static extern bool FindClose(IntPtr handle);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    private static extern bool DeleteFileW(string path);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    private static extern bool RemoveDirectoryW(string path);

    private static Win32Exception CleanupError(int error)
    {
        return new Win32Exception(error, "Falha ao limpar a pasta temporária do MapID (erro " + error + ").");
    }

    private static void RemoveOwnedScratch(string root)
    {
        RemoveOwnedScratchExtended(Extended(root));
    }

    private static void RemoveOwnedScratchExtended(string root)
    {
        uint rootFlags = GetFileAttributesW(root);
        if (rootFlags == InvalidAttributes) throw CleanupError(Marshal.GetLastWin32Error());
        Need((rootFlags & ReparseAttribute) == 0 && (rootFlags & DirectoryAttribute) != 0,
             "Redirecionamento ou arquivo inesperado na pasta temporária.");
        ScratchEntry item;
        IntPtr handle = FindFirstFileW(root + @"\*", out item);
        if (handle == new IntPtr(-1))
        {
            int error = Marshal.GetLastWin32Error();
            if (error != FileNotFound && error != NoMoreFiles) throw CleanupError(error);
        }
        else
        {
            try
            {
                do
                {
                    if (item.Name == "." || item.Name == "..") continue;
                    Need(!String.IsNullOrEmpty(item.Name) && item.Name.IndexOfAny(new[] { '\\', '/', ':' }) < 0,
                         "Nome inesperado na pasta temporária.");
                    string child = root + @"\" + item.Name;
                    uint flags = GetFileAttributesW(child);
                    if (flags == InvalidAttributes) throw CleanupError(Marshal.GetLastWin32Error());
                    Need((item.Attributes & ReparseAttribute) == 0 && (flags & ReparseAttribute) == 0,
                         "Redirecionamento na pasta temporária.");
                    if ((flags & DirectoryAttribute) != 0) RemoveOwnedScratchExtended(child);
                    else
                    {
                        if ((flags & ReadOnlyAttribute) != 0 && !SetFileAttributesW(child, flags & ~ReadOnlyAttribute))
                            throw CleanupError(Marshal.GetLastWin32Error());
                        if (!DeleteFileW(child)) throw CleanupError(Marshal.GetLastWin32Error());
                    }
                } while (FindNextFileW(handle, out item));
                int final = Marshal.GetLastWin32Error();
                if (final != NoMoreFiles) throw CleanupError(final);
            }
            finally { FindClose(handle); }
        }
        if (!RemoveDirectoryW(root)) throw CleanupError(Marshal.GetLastWin32Error());
    }

    private static void VerifyPortableTools(string cache, Dictionary<string, Pin> manifest)
    {
        var work = Path.Combine(cache, "probe-" + Guid.NewGuid().ToString("N"));
        OrdinaryPath(work);
        Need(!Directory.Exists(work) && !File.Exists(work), "Pasta temporária ocupada.");
        Directory.CreateDirectory(work);
        try
        {
            foreach (var key in new[] { "python", "git" })
            {
                string archive;
                Acquire(key, manifest[key], cache, out archive);
                ExtractTool(archive, manifest[key], Path.Combine(work,key));
            }
            Probe(Path.Combine(work, "python", "python.exe"), "-I --version", work,
                  "Python " + manifest["python"].version);
            Probe(Path.Combine(work, "git", "cmd", "git.exe"), "--version", work,
                  "git version " + manifest["git"].version.Substring(0,manifest["git"].version.LastIndexOf('.')));
        }
        finally
        {
            RemoveOwnedScratch(work);
        }
        Console.WriteLine("MAPID_SETUP_PORTABLE_TOOLS_EXECUTED tools=2 scratch_removed=1 game_installed=0");
    }


    private const string RecipeOrigin = "https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git";

    private static string RecipeRevision()
    {
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("blue-mapid-recipe.txt"))
        {
            Need(stream != null, "Pin da receita ausente.");
            using (var reader = new StreamReader(stream))
            {
                string rev = reader.ReadToEnd().Trim();
                Need(Regex.IsMatch(rev, @"\A[0-9a-f]{40}\z"), "Pin da receita inválido.");
                return rev;
            }
        }
    }

    private static string RunGit(string exe, string work, string home, string args, string step, int timeout)
    {
        OrdinaryPath(exe);
        var start = new ProcessStartInfo(exe, args);
        start.WorkingDirectory = work;
        start.UseShellExecute = false;
        start.RedirectStandardOutput = true;
        start.RedirectStandardError = true;
        start.CreateNoWindow = true;
        var keys = new List<string>();
        foreach (string key in start.EnvironmentVariables.Keys)
            if (key.StartsWith("GIT_", StringComparison.OrdinalIgnoreCase) ||
                key.StartsWith("GCM_", StringComparison.OrdinalIgnoreCase) ||
                key.Equals("SSH_AUTH_SOCK", StringComparison.OrdinalIgnoreCase))
                keys.Add(key);
        foreach (var key in keys) start.EnvironmentVariables.Remove(key);
        start.EnvironmentVariables["HOME"] = home;
        start.EnvironmentVariables["XDG_CONFIG_HOME"] = home;
        start.EnvironmentVariables["GIT_CONFIG_NOSYSTEM"] = "1";
        start.EnvironmentVariables["GIT_CONFIG_GLOBAL"] = Path.Combine(home,"empty.gitconfig");
        start.EnvironmentVariables["GIT_TERMINAL_PROMPT"] = "0";
        start.EnvironmentVariables["GCM_INTERACTIVE"] = "never";
        start.EnvironmentVariables["GIT_ALLOW_PROTOCOL"] = "https";
        using (var process = Process.Start(start))
        {
            var output = process.StandardOutput.ReadToEndAsync();
            var errors = process.StandardError.ReadToEndAsync();
            string activity = step == "fetch" || step == "recipe" ? "download da revisão oficial" :
                              step == "checkout" ? "download dos arquivos do projeto" : null;
            if (!WaitForStage(process,timeout,activity))
            {
                process.Kill();
                throw new InvalidOperationException("Tempo esgotado na receita oficial (" + step + ").");
            }
            Need(process.ExitCode == 0, "Falha na receita oficial (" + step + ", Git " + process.ExitCode + ").");
            return output.Result.Trim();
        }
    }

    private static void VerifyRecipe(string cache, Dictionary<string, Pin> manifest, bool materialize, bool assemble = false, bool install = false, bool phase2 = false)
    {
        string rev = RecipeRevision();
        string work = Path.Combine(cache, "recipe-" + Guid.NewGuid().ToString("N"));
        OrdinaryPath(work);
        Need(!Directory.Exists(work) && !File.Exists(work), "Pasta temporária ocupada.");
        Directory.CreateDirectory(work);
        Exception primaryFailure = null;
        try
        {
            string archive;
            Acquire("git", manifest["git"], cache, out archive);
            ExtractTool(archive, manifest["git"], Path.Combine(work,"git"));
            string exe = Path.Combine(work,"git","cmd","git.exe");
            string repo = Path.Combine(work,"project");
            string home = Path.Combine(work,"home");
            Directory.CreateDirectory(repo);
            Directory.CreateDirectory(home);
            File.WriteAllText(Path.Combine(home,"empty.gitconfig"),"");
            RunGit(exe, repo, home, "init -q", "init", 10000);
            RunGit(exe, repo, home, "remote add origin " + RecipeOrigin, "origin", 10000);
            RunGit(exe, repo, home, "config remote.origin.promisor true", "promisor", 10000);
            RunGit(exe, repo, home, "config remote.origin.partialclonefilter blob:none", "filter", 10000);
            Progress("Consultando a revisão oficial no GitHub.");
            RunGit(exe, repo, home, "-c http.version=HTTP/1.1 fetch --no-tags --depth=1 --filter=blob:none origin " + rev, "fetch", 150000);
            Need(RunGit(exe, repo, home, "rev-parse --verify FETCH_HEAD^{commit}", "revision", 10000) ==
                 rev, "A revisão recebida não confere com o instalador.");
            string recipe = RunGit(exe, repo, home, "-c http.version=HTTP/1.1 show " + rev +
                                   ":scripts/mapid_windows/stage_checkout.py", "recipe", 60000);
            Need(recipe.Contains("MAPID_SETUP_SHARED_RECIPE_990_STAGED") &&
                 recipe.Contains("def stage_recipe("), "A revisão não contém a receita esperada.");
            if (materialize)
            {
                RunGit(exe, repo, home, "config core.sparseCheckout true", "sparse", 10000);
                RunGit(exe, repo, home, "config core.longpaths true", "longpaths", 10000);
                RunGit(exe, repo, home, "config core.autocrlf false", "bytes", 10000);
                string include = "/scripts/\n/qa/\n/data/\n/server/\n/docs/\n";
                if (assemble)
                    include += "/assets/music/\n/site/assets/fan-pokemon.tar.gz\n/site/assets/fan-extras.tar.gz\n"+
                               "/site/public/data/\n/site/public/assets/future-eevee/sprites-atlas.png\n";
                File.WriteAllText(Path.Combine(repo,".git","info","sparse-checkout"),include);
                Progress("Baixando os arquivos do projeto. Esta etapa pode demorar.");
                RunGit(exe, repo, home, "-c http.version=HTTP/1.1 checkout --quiet --detach " + rev,
                       "checkout", 240000);
                Need(RunGit(exe, repo, home, "rev-parse --verify HEAD", "head", 10000) == rev &&
                     (assemble || !Directory.Exists(Path.Combine(repo,"assets"))) &&
                     (assemble || !Directory.Exists(Path.Combine(repo,"site"))) &&
                     !Directory.Exists(Path.Combine(repo,".github")) &&
                     !File.Exists(Path.Combine(repo,"AGENTS.md")), "Checkout fora do escopo da sonda.");
                string pythonArchive;
                Acquire("python", manifest["python"], cache, out pythonArchive);
                ExtractTool(pythonArchive, manifest["python"], Path.Combine(work,"python"));
                string probe = "-I -B -c \"import runpy; a=runpy.run_path('scripts/mapid_windows/stage_checkout.py'); " +
                    "assert callable(a['stage_recipe']); print('mapid-recipe-import-ok', flush=True)\"";
                Probe(Path.Combine(work,"python","python.exe"), probe, repo, "mapid-recipe-import-ok");
                if (assemble)
                {
                    string archive7z;
                    PrepareSevenZip(cache,work,out archive7z);
                    Progress("Baixando as fontes do jogo e preparando a montagem local.");
                    RunSourceAssembly(work,repo,exe,home,phase2 ? "--phase2 " + rev : (install ? rev : null),phase2);
                }
            }
        }
        catch (Exception ex)
        {
            primaryFailure = ex;
            throw;
        }
        finally
        {
            try { RemoveOwnedScratch(work); }
            catch (Exception cleanup)
            {
                if (primaryFailure == null) throw;
                Console.Error.WriteLine("MAPID_SETUP_SCRATCH_CLEANUP_ALSO_FAILED type=" + cleanup.GetType().Name +
                                        " code=" + cleanup.HResult);
            }
        }
        if (install)
            Console.WriteLine("MAPID_SETUP_EXE_INSTALL_OK revision=" + rev + " scratch_removed=1");
        else if (phase2)
            Console.WriteLine("MAPID_SETUP_PHASE2_QA_OK revision=" + rev + " scratch_removed=1 game_installed=0");
        else if (assemble)
            Console.WriteLine("MAPID_SETUP_EXE_OFFICIAL_SOURCE_ASSEMBLY_OK revision=" + rev + " scratch_removed=1 game_installed=0");
        else if (materialize)
            Console.WriteLine("MAPID_SETUP_OFFICIAL_RECIPE_CHECKOUT_OK revision=" + rev + " import=1 game_installed=0");
        else
            Console.WriteLine("MAPID_SETUP_OFFICIAL_RECIPE_PIN_VERIFIED revision=" + rev + " recipe_read=1 game_installed=0");
    }


    private static Pin SevenZipPin()
    {
        return new Pin {
            version = "26.06",
            url = "https://github.com/ip7z/7zip/releases/download/26.06/7z2606-extra.7z",
            sha256 = "396c180f12d2247c24b0b1fcd482c6fc2a2700f61211ffede1061dd971f5e104"
        };
    }

    private static string PrepareSevenZip(string cache, string work, out string source)
    {
        var pin = SevenZipPin();
        string result = Acquire("7zip", pin, cache, out source);
        var bootPin = new Pin {
            version = "26.06",
            url = "https://github.com/ip7z/7zip/releases/download/26.06/7zr.exe",
            sha256 = "e80db2dad715a6c5adabe292d31ed54e11f4e9b99ca349827b50573b175891bc"
        };
        string cached;
        string bootstrapResult = Acquire("7zr", bootPin, cache, out cached);
        if (bootstrapResult == "download") result = "download";
        string bootstrap = Path.Combine(work, "7zr.exe");
        File.Copy(cached, bootstrap, false);
        Need(Hash(bootstrap) == bootPin.sha256, "SHA-256 da ferramenta inicial não confere.");
        using (var guard = new FileStream(source, FileMode.Open, FileAccess.Read, FileShare.Read))
        using (var sha = SHA256.Create())
        {
            Need(BitConverter.ToString(sha.ComputeHash(guard)).Replace("-", "").ToLowerInvariant() ==
                 pin.sha256, "SHA-256 mudou antes da extração do 7-Zip.");
            Probe(bootstrap, "x -y -bd \"" + source + "\" x64/7za.exe", work, "7-Zip", "Everything is Ok");
        }
        var exe = Path.Combine(work, "x64", "7za.exe");
        OrdinaryPath(exe);
        Need(File.Exists(exe) && new FileInfo(exe).Length > 200000 &&
             new FileInfo(exe).Length < 10*1024*1024, "Ferramenta 7-Zip incompleta.");
        Probe(exe, "i", work, "7-Zip", "26.06");
        return result;
    }

    private static void VerifySevenZip(string cache)
    {
        var work = Path.Combine(cache, "7zip-" + Guid.NewGuid().ToString("N"));
        OrdinaryPath(work);
        Need(!Directory.Exists(work) && !File.Exists(work), "Pasta temporária ocupada.");
        Directory.CreateDirectory(work);
        try
        {
            string archive;
            string result = PrepareSevenZip(cache, work, out archive);
            Probe(Path.Combine(work, "x64", "7za.exe"),
                  "l -ba \"" + archive + "\" x64/7za.exe", work, "", "7za.exe");
            Console.WriteLine("MAPID_SETUP_7ZIP_OFFICIAL_VERIFIED " + result + " x64=1 game_installed=0");
        }
        finally
        {
            RemoveOwnedScratch(work);
        }
    }


    private static void RunSourceAssembly(string work, string repo, string git, string home, string assemblyArguments, bool phase2)
    {
        var pythonHome = Path.Combine(work,"python");
        foreach (var config in Directory.GetFiles(pythonHome,"*._pth"))
        {
            OrdinaryPath(config);
            File.Delete(config);
        }
        var scratch = Path.Combine(work,"scratch");
        Directory.CreateDirectory(scratch);
        var seven = Path.Combine(work,"x64","7za.exe");
        var py = Path.Combine(pythonHome,"python.exe");
        string args = "-B scripts/mapid_windows/assemble_sources.py \"" + scratch + "\" \"" + seven + "\" \"" + git + "\"";
        if (assemblyArguments != null) args += " " + assemblyArguments;
        var start = new ProcessStartInfo(py,args);
        start.WorkingDirectory = repo;
        start.UseShellExecute = false;
        start.CreateNoWindow = true;
        var keys = new List<string>();
        foreach (string key in start.EnvironmentVariables.Keys)
            if (key.StartsWith("GIT_",StringComparison.OrdinalIgnoreCase) ||
                key.StartsWith("PYTHON",StringComparison.OrdinalIgnoreCase) ||
                key.StartsWith("GCM_",StringComparison.OrdinalIgnoreCase) ||
                key.Equals("GH_TOKEN",StringComparison.OrdinalIgnoreCase) ||
                key.Equals("GITHUB_TOKEN",StringComparison.OrdinalIgnoreCase) ||
                key.Equals("SSH_AUTH_SOCK",StringComparison.OrdinalIgnoreCase))
                keys.Add(key);
        foreach (var key in keys) start.EnvironmentVariables.Remove(key);
        var env = start.EnvironmentVariables;
        env["PATH"] = Path.GetDirectoryName(git) + ";" + Environment.SystemDirectory + ";" +
                      Environment.GetFolderPath(Environment.SpecialFolder.Windows);
        env["PYTHONHOME"] = pythonHome;
        env["PYTHONNOUSERSITE"] = "1";
        env["PYTHONUTF8"] = "1";
        env["PYTHONUNBUFFERED"] = "1";
        env["HOME"] = home;
        env["XDG_CONFIG_HOME"] = home;
        env["GIT_CONFIG_NOSYSTEM"] = "1";
        env["GIT_CONFIG_GLOBAL"] = Path.Combine(home,"empty.gitconfig");
        env["GIT_TERMINAL_PROMPT"] = "0";
        env["GCM_INTERACTIVE"] = "never";
        env["GIT_ALLOW_PROTOCOL"] = "https";
        env["GIT_CONFIG_COUNT"] = "2";
        env["GIT_CONFIG_KEY_0"] = "core.longpaths";
        env["GIT_CONFIG_VALUE_0"] = "true";
        env["GIT_CONFIG_KEY_1"] = "http.version";
        env["GIT_CONFIG_VALUE_1"] = "HTTP/1.1";
        start.RedirectStandardOutput = true;
        start.RedirectStandardError = true;
        using (var process = new Process())
        {
            process.StartInfo=start;
            process.OutputDataReceived += (sender, e) => { if (e.Data != null) Console.WriteLine(e.Data); };
            process.ErrorDataReceived += (sender, e) => { if (e.Data != null) Console.Error.WriteLine(e.Data); };
            Need(process.Start(), "Não foi possível iniciar a montagem.");
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            // An official install compiles the full game locally. Keep a bound,
            // but allow more time on slower desktops than for a recipe-only check.
            int minutes = phase2 ? 40 : (assemblyArguments == null ? 25 : 75);
            Progress("Montando e verificando o jogo neste computador.");
            if (!WaitForStage(process, minutes * 60000, "montagem e verificação do jogo"))
            {
                process.Kill();
                throw new InvalidOperationException("O tempo da montagem ultrapassou " + minutes + " minutos.");
            }
            process.WaitForExit();
            Need(process.ExitCode == 0, "A montagem oficial falhou; nenhum jogo foi instalado.");
        }
    }


    private static string DeploymentRoot()
    {
        var root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                "BlueMapIDLabDeployment");
        OrdinaryPath(root);
        return root;
    }

    private static string VerifiedInstalledGame(string rev, bool full = false)
    {
        var root = DeploymentRoot();
        var state = Path.Combine(root,"state.json");
        OrdinaryPath(state);
        if (!File.Exists(state)) return null;
        var owner = Path.Combine(root,".mapid-deployment");
        OrdinaryPath(owner);
        Need(File.Exists(owner) && new FileInfo(owner).Length <= 80 &&
             File.ReadAllText(owner) == "blue-mapid-lab-deployment-v1", "Pasta de instalação não reconhecida.");
        var json = new JavaScriptSerializer { MaxJsonLength = 33554432 };
        Need(new FileInfo(state).Length <= 4096, "Estado de instalação inválido.");
        var wire = json.Deserialize<Dictionary<string,object>>(File.ReadAllText(state));
        Need(wire != null && wire.Count == 3 && wire.ContainsKey("schema") &&
             (wire["schema"] as string) == "blue-mapid-lab-deployment-v1" && wire.ContainsKey("current"),
             "Estado de instalação inválido.");
        var current = wire["current"] as Dictionary<string,object>;
        Need(current != null && current.Count == 2 && current.ContainsKey("revision") &&
             current.ContainsKey("manifest_sha256"), "Revisão instalada inválida.");
        string active = current["revision"] as string;
        string pin = current["manifest_sha256"] as string;
        Need(Regex.IsMatch(active ?? "", @"\A[0-9a-f]{40}\z") &&
             Regex.IsMatch(pin ?? "", @"\A[0-9a-f]{64}\z"), "Revisão instalada inválida.");
        if (active != rev) return null;
        string folder = Path.Combine(root,"versions",active);
        string manifest = Path.Combine(folder,"manifest.json");
        OrdinaryPath(manifest);
        Need(File.Exists(manifest) && new FileInfo(manifest).Length <= 33554432 &&
             Hash(manifest) == pin, "Manifesto da revisão não confere.");
        var index = json.Deserialize<Dictionary<string,object>>(File.ReadAllText(manifest));
        Need(index != null && index.ContainsKey("revision") && (index["revision"] as string) == rev &&
             index.ContainsKey("files"), "Índice da revisão não confere.");
        var files = index["files"] as Dictionary<string,object>;
        var runtime = Path.Combine(folder,"runtime");
        string[] essentials = { "Game.exe", "Game.ini", "Data/Scripts.rxdata", "Data/MapInfos.rxdata",
                                "Data/Tilesets.rxdata", "mkxp.json" };
        Need(files != null, "Lista de arquivos ausente.");
        foreach (var key in essentials)
            Need(files.ContainsKey(key), "Arquivo essencial fora do manifesto.");
        IEnumerable<string> checkedFiles = full ? (IEnumerable<string>)files.Keys : essentials;
        foreach (var key in checkedFiles)
        {
            Need(Regex.IsMatch(key, @"\A[^\\:]+\z"), "Caminho inválido no manifesto.");
            foreach (string part in key.Split('/'))
                Need(part.Length > 0 && part != "." && part != ".." && !part.EndsWith(".") &&
                     !part.EndsWith(" ") && part.IndexOfAny(Path.GetInvalidFileNameChars()) < 0,
                     "Caminho inválido no manifesto.");
            var row = files[key] as Dictionary<string,object>;
            var path = Path.Combine(runtime,key.Replace('/',Path.DirectorySeparatorChar));
            OrdinaryPath(path);
            Need(row != null && row.ContainsKey("sha256") && File.Exists(path) &&
                 Hash(path) == (row["sha256"] as string), "Arquivo instalado alterado: " + key);
        }
        return Path.Combine(runtime,"Game.exe");
    }

    private const string GameLinkName = "Pokemon Blue - MapID Lab.lnk";
    private const string GameLinkOwner = "Blue MapID Lab - atalho direto para o jogo";

    private static object LinkGet(object link, string name)
    {
        return link.GetType().InvokeMember(name, BindingFlags.GetProperty, null, link, null);
    }

    private static void LinkSet(object link, string name, string value)
    {
        link.GetType().InvokeMember(name, BindingFlags.SetProperty, null, link, new object[] { value });
    }

    private static object OpenLink(object shell, string path)
    {
        return shell.GetType().InvokeMember("CreateShortcut", BindingFlags.InvokeMethod,
                                            null, shell, new object[] { path });
    }

    private static void ReleaseCom(object obj)
    {
        if (obj != null && Marshal.IsComObject(obj)) Marshal.FinalReleaseComObject(obj);
    }

    private static void WriteGameLink(string game)
    {
        string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        Need(!String.IsNullOrWhiteSpace(desktop) && Directory.Exists(desktop), "Área de trabalho não encontrada.");
        string destination = Path.Combine(desktop, GameLinkName);
        OrdinaryPath(destination);
        bool exists = File.Exists(destination);
        Need(!Directory.Exists(destination), "O nome já está em uso na área de trabalho.");
        string ownedTargets = @"\A" + Regex.Escape(Path.Combine(DeploymentRoot(), "versions") + Path.DirectorySeparatorChar) +
                              @"[0-9a-f]{40}\\runtime\\Game\.exe\z";
        string work = Path.GetDirectoryName(game);
        string temporary = Path.Combine(desktop, ".blue-mapid-" + Guid.NewGuid().ToString("N") + ".lnk");
        object shell = null, old = null, link = null, check = null;
        try
        {
            var shellType = Type.GetTypeFromProgID("WScript.Shell", true);
            shell = Activator.CreateInstance(shellType);
            if (exists)
            {
                old = OpenLink(shell, destination);
                string target = LinkGet(old, "TargetPath") as string;
                Need((LinkGet(old, "Description") as string) == GameLinkOwner &&
                     Regex.IsMatch(target ?? "", ownedTargets, RegexOptions.IgnoreCase | RegexOptions.CultureInvariant) &&
                     (LinkGet(old, "Arguments") as string) == "",
                     "Já existe um atalho com esse nome. Ele não foi alterado.");
                if (String.Equals(target, game, StringComparison.OrdinalIgnoreCase) &&
                    String.Equals(LinkGet(old, "WorkingDirectory") as string, work, StringComparison.OrdinalIgnoreCase))
                    return;
                ReleaseCom(old);
                old = null;
            }

            link = OpenLink(shell, temporary);
            LinkSet(link, "TargetPath", game);
            LinkSet(link, "WorkingDirectory", work);
            LinkSet(link, "Arguments", "");
            LinkSet(link, "Description", GameLinkOwner);
            link.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, link, null);
            ReleaseCom(link);
            link = null;
            check = OpenLink(shell, temporary);
            Need(String.Equals(LinkGet(check, "TargetPath") as string, game, StringComparison.OrdinalIgnoreCase) &&
                 String.Equals(LinkGet(check, "WorkingDirectory") as string, work, StringComparison.OrdinalIgnoreCase) &&
                 (LinkGet(check, "Arguments") as string) == "" &&
                 (LinkGet(check, "Description") as string) == GameLinkOwner,
                 "O atalho salvo não aponta diretamente para o jogo.");
            ReleaseCom(check);
            check = null;
            OrdinaryPath(destination);
            if (exists) File.Replace(temporary, destination, null);
            else File.Move(temporary, destination);
        }
        finally
        {
            ReleaseCom(check);
            ReleaseCom(link);
            ReleaseCom(old);
            ReleaseCom(shell);
            if (File.Exists(temporary)) File.Delete(temporary);
        }
    }

    private static void TryGameLink(string game)
    {
        Exception problem = null;
        var worker = new System.Threading.Thread(() => {
            try { WriteGameLink(game); }
            catch (Exception error) { problem = error; }
        });
        worker.SetApartmentState(System.Threading.ApartmentState.STA);
        worker.Start();
        worker.Join();
        if (problem == null) Console.WriteLine("MAPID_SETUP_DESKTOP_LINK_OK direct_game=1");
        else Console.WriteLine("MAPID_SETUP_DESKTOP_LINK_UNAVAILABLE: " + problem.Message);
    }

    private static void InstallOrPlay(string op, Dictionary<string,Pin> manifest)
    {
        string rev = RecipeRevision();
        string game = VerifiedInstalledGame(rev, op == "--install");
        if (game != null && op != "--play") TryGameLink(game);
        if (op == "--play" || (op == "" && game != null))
        {
            Need(game != null, "Instale esta revisão antes de jogar.");
            var start = new ProcessStartInfo(game);
            start.WorkingDirectory = Path.GetDirectoryName(game);
            start.UseShellExecute = false;
            using (var child = Process.Start(start))
            {
                Need(child != null, "Não foi possível abrir o jogo.");
                Console.WriteLine("MAPID_SETUP_GAME_STARTED pid=" + child.Id + " revision=" + rev);
            }
            return;
        }
        if (game != null)
        {
            Console.WriteLine("MAPID_SETUP_EXE_INSTALL_UNCHANGED revision=" + rev + " downloads=0");
            return;
        }
        ShowProgress = true;
        Progress("Iniciando a instalação. Deixe esta janela aberta.");
        VerifyRecipe(OwnedCache(),manifest,true,true,true);
        game = VerifiedInstalledGame(rev);
        Need(game != null, "A instalação não foi ativada.");
        TryGameLink(game);
        Console.WriteLine("Instalação concluída.");
    }

    internal static int Main(string[] args)
    {
        try
        {
            EnableLongScratchPaths();
            Need(Environment.Is64BitOperatingSystem, "Este laboratório requer Windows de 64 bits.");
            Need(args.Length <= 1, "Opção inválida.");
            string op = args.Length == 0 ? "" : args[0];
            Need(op == "" || op == "--install" || op == "--play" ||
                 op == "--verify-official-tools" || op == "--verify-portable-tools" ||
                 op == "--verify-official-recipe" || op == "--verify-recipe-checkout" ||
                 op == "--verify-official-7zip" || op == "--verify-source-assembly" ||
                 op == "--verify-long-scratch" || op == "--verify-phase2-migration", "Opção inválida.");
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            var manifest = Pins();
            Need(manifest != null && manifest.Count == 2 &&
                 manifest.ContainsKey("python") && manifest.ContainsKey("git"), "Manifesto de ferramentas diferente.");
            if (op == "" || op == "--install" || op == "--play")
            {
                InstallOrPlay(op,manifest);
                return 0;
            }
            if (op == "--verify-phase2-migration")
            {
                Need(Environment.GetEnvironmentVariable("GITHUB_ACTIONS") == "true" &&
                     Environment.GetEnvironmentVariable("GITHUB_REF") == "refs/heads/qa/mapid-windows-phase2" &&
                     Environment.GetEnvironmentVariable("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
                     Environment.GetEnvironmentVariable("GITHUB_SHA") == RecipeRevision(),
                     "A migração sintética só pode rodar no workflow oficial de QA.");
                VerifyRecipe(OwnedCache(), manifest, true, true, phase2: true);
                return 0;
            }
            string cache = OwnedCache();
            if (args[0] == "--verify-long-scratch")
            {
                VerifyLongScratch(cache);
                return 0;
            }
            if (args[0] == "--verify-source-assembly")
            {
                VerifyRecipe(cache, manifest, true, true);
                return 0;
            }
            if (args[0] == "--verify-official-7zip")
            {
                VerifySevenZip(cache);
                return 0;
            }
            if (args[0] == "--verify-official-recipe" || args[0] == "--verify-recipe-checkout")
            {
                VerifyRecipe(cache, manifest, args[0] == "--verify-recipe-checkout");
                return 0;
            }
            if (args[0] == "--verify-portable-tools")
            {
                VerifyPortableTools(cache, manifest);
                return 0;
            }
            foreach (var key in new[] { "python", "git" })
            {
                string archive;
                Console.WriteLine("MAPID_SETUP_TOOL_VERIFIED " + key + " " + Acquire(key, manifest[key], cache, out archive));
            }
            return 0;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine("BLUE_MAPID_SETUP_REFUSED: " + error.Message);
            return 17;
        }
    }
}
