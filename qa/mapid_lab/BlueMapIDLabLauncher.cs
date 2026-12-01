using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;

[assembly: AssemblyTitle("Blue MapID Lab")]
[assembly: AssemblyProduct("Blue MapID Lab")]
[assembly: AssemblyDescription("Separate Windows entry point for the isolated Blue MapID Lab")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class Launcher
{
    internal const string InstallName = "Blue-MapID-Lab";
    internal const string IdentityFile = ".blue-mapid-lab-owner";
    internal const string IdentityValue = "blue-mapid-lab-launcher-v1\n";
    private const string SaveOverride = "BLUE_MAPID_LAB_SAVE_DIR";
    private const string AppOverride = "BLUE_MAPID_LAB_APP_DIR";
    private const string InstallOverride = "BLUE_MAPID_LAB_INSTALL_DIR";
    private const int Refused = 17;

    private static void Require(bool test, string reason)
    {
        if (!test) throw new InvalidOperationException(reason);
    }

    private static string Normalized(string path)
    {
        Require(!String.IsNullOrWhiteSpace(path) && path.Length > 3 &&
                Char.IsLetter(path[0]) && path[1] == ':' &&
                (path[2] == '\\' || path[2] == '/'), "not a local absolute Windows path");
        string full = Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        Require(full.Length > 3, "drive root is not a Lab directory");
        return full;
    }

    private static bool Same(string x, string y)
    {
        return String.Equals(x, y, StringComparison.OrdinalIgnoreCase);
    }

    private static bool Inside(string path, string owner)
    {
        return Same(path, owner) ||
               path.StartsWith(owner + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase);
    }

    private static void NonMixed(string x, string y)
    {
        Require(!Inside(x, y) && !Inside(y, x), "mixed Lab install/app/save roots");
    }

    private static void NonRedirected(string path)
    {
        string cursor = Normalized(path);
        while (!String.IsNullOrEmpty(cursor))
        {
            string name = Path.GetFileName(cursor.TrimEnd('\\', '/')).Replace("-", "").Replace("_", "").Replace(" ", "");
            Require(!Same(name, "BlueStory"), "legacy installation or data path refused");
            try
            {
                Require((File.GetAttributes(cursor) & FileAttributes.ReparsePoint) == 0, "redirected Lab path refused");
            }
            catch (FileNotFoundException) {}
            catch (DirectoryNotFoundException) {}
            cursor = Path.GetDirectoryName(cursor);
        }
    }

    private static string KnownRoot(Environment.SpecialFolder folder, string name)
    {
        string actual = Normalized(Environment.GetFolderPath(folder));
        string supplied = Environment.GetEnvironmentVariable(name);
        if (!String.IsNullOrEmpty(supplied))
            Require(Same(actual, Normalized(supplied)), "mixed Windows profile path:" + name);
        NonRedirected(actual);
        Require(Directory.Exists(actual), "Windows profile folder is absent");
        return actual;
    }

    private static void CheckOwned(string dir, bool mustExist)
    {
        NonRedirected(dir);
        string marker = Path.Combine(dir, IdentityFile);
        Require(!File.Exists(dir), "Lab directory is a file");
        if (!Directory.Exists(dir))
        {
            Require(!mustExist, "Lab install directory is absent");
            return;
        }
        Require(File.Exists(marker), "preexisting directory has no Lab owner");
        NonRedirected(marker);
        Require(new FileInfo(marker).Length == Encoding.ASCII.GetByteCount(IdentityValue) &&
                String.Equals(File.ReadAllText(marker), IdentityValue, StringComparison.Ordinal),
                "preexisting directory belongs to another app");
    }

    private static void Claim(string dir)
    {
        if (Directory.Exists(dir))
        {
            CheckOwned(dir, true);
            return;
        }
        Directory.CreateDirectory(dir);
        NonRedirected(dir);
        using (FileStream f = new FileStream(Path.Combine(dir, IdentityFile), FileMode.CreateNew, FileAccess.Write))
        {
            byte[] data = Encoding.ASCII.GetBytes(IdentityValue);
            f.Write(data, 0, data.Length);
        }
        CheckOwned(dir, true);
    }

    private static string Hash(string path)
    {
        NonRedirected(path);
        using (SHA256 sha = SHA256.Create())
        using (FileStream file = File.OpenRead(path))
            return BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
    }

    private static int Main(string[] args)
    {
        try
        {
            Require(args.Length == 0, "no paths or switches accepted");
            foreach (string key in new[] { SaveOverride, AppOverride, InstallOverride, "BLUE_MAPID_LAB_PARENT_PID" })
                Require(Environment.GetEnvironmentVariable(key) == null, "caller attempted to select a Lab root");

            string exe = Process.GetCurrentProcess().MainModule.FileName;
            Require(Same(Path.GetFileName(exe), InstallName + ".exe"), "wrong Lab executable identity");
            string install = Normalized(Path.GetDirectoryName(exe));
            Require(Same(Path.GetFileName(install), InstallName), "wrong Lab install folder identity");
            CheckOwned(install, true);

            string appBase = KnownRoot(Environment.SpecialFolder.LocalApplicationData, "LOCALAPPDATA");
            string saveBase = KnownRoot(Environment.SpecialFolder.ApplicationData, "APPDATA");
            NonMixed(appBase, saveBase);
            string app = Path.Combine(appBase, LabPackage.DataOrg, LabPackage.DataApp, "App");
            string save = Path.Combine(saveBase, LabPackage.DataOrg, LabPackage.DataApp);
            NonMixed(install, appBase);
            NonMixed(install, saveBase);
            NonMixed(install, app);
            NonMixed(install, save);
            NonMixed(app, save);
            CheckOwned(app, false);
            CheckOwned(save, false);

            string runtime = Path.Combine(install, "runtime");
            Require(Directory.Exists(runtime), "missing Lab runtime");
            NonRedirected(runtime);
            string game = Path.Combine(runtime, "Game.exe");
            Require(File.Exists(game) && Same(Hash(game), LabPackage.RuntimeSha256), "Lab runtime identity does not match the package");
            if (LabPackage.RuntimeConfigSha256.Length != 0)
            {
                string config = Path.Combine(runtime, "mkxp.json");
                Require(File.Exists(config) && Same(Hash(config), LabPackage.RuntimeConfigSha256), "Lab runtime config differs");
                string localConfig = Path.Combine(save, "mkxp.json");
                Require(!File.Exists(localConfig) && !Directory.Exists(localConfig), "mixed per-user runtime configuration refused");
            }

            Claim(app);
            Claim(save);
            ProcessStartInfo start = new ProcessStartInfo(game);
            start.WorkingDirectory = runtime;
            start.UseShellExecute = false;
            start.EnvironmentVariables[AppOverride] = app;
            start.EnvironmentVariables[SaveOverride] = save;
            start.EnvironmentVariables[InstallOverride] = install;
            start.EnvironmentVariables["BLUE_MAPID_LAB_PARENT_PID"] = Process.GetCurrentProcess().Id.ToString();
            start.EnvironmentVariables["BLUE_MAPID_LAB_RUNTIME_KIND"] = LabPackage.RuntimeKind;
            using (Process child = Process.Start(start))
            {
                Require(child != null, "failed to start Lab runtime");
                child.WaitForExit();
                return child.ExitCode;
            }
        }
        catch (Exception error)
        {
            Console.Error.WriteLine("BLUE_MAPID_LAB_REFUSED: " + error.Message);
            return Refused;
        }
    }
}
