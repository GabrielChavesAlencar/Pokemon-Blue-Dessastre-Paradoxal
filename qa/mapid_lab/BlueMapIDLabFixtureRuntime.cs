using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;

[assembly: AssemblyTitle("Blue MapID Lab fixture runtime")]
[assembly: AssemblyDescription("Compiled disposable protocol witness; not the Pokémon engine")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class FixtureRuntime
{
    private const string SlotPayload = "blue-mapid-lab fixture slot v1\n";

    private static int Main(string[] args)
    {
        try
        {
            if (args.Length != 0 || Environment.GetEnvironmentVariable("BLUE_MAPID_LAB_RUNTIME_KIND") != "compiled-fixture")
                throw new InvalidOperationException("not a normal Lab fixture launch");
            string app = Environment.GetEnvironmentVariable("BLUE_MAPID_LAB_APP_DIR");
            string save = Environment.GetEnvironmentVariable("BLUE_MAPID_LAB_SAVE_DIR");
            string install = Environment.GetEnvironmentVariable("BLUE_MAPID_LAB_INSTALL_DIR");
            string parent = Environment.GetEnvironmentVariable("BLUE_MAPID_LAB_PARENT_PID");
            int parentPid;
            if (String.IsNullOrEmpty(app) || String.IsNullOrEmpty(save) || String.IsNullOrEmpty(install) ||
                !Int32.TryParse(parent, out parentPid) || parentPid <= 0 ||
                !File.Exists(Path.Combine(app, ".blue-mapid-lab-owner")) ||
                !File.Exists(Path.Combine(save, ".blue-mapid-lab-owner")) ||
                !String.Equals(Environment.CurrentDirectory, Path.Combine(install, "runtime"), StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Lab fixture roots were not selected by the launcher");
            string spot = Path.Combine(save, "LabSynthetic.rxdata");
            string runType;
            if (File.Exists(spot))
            {
                if (File.ReadAllText(spot) != SlotPayload) throw new InvalidOperationException("foreign bytes in Lab fixture slot");
                runType = "reopen";
            }
            else
            {
                using (FileStream f = new FileStream(spot, FileMode.CreateNew, FileAccess.Write))
                {
                    byte[] data = Encoding.ASCII.GetBytes(SlotPayload);
                    f.Write(data, 0, data.Length);
                }
                runType = "create";
            }
            int child = Process.GetCurrentProcess().Id;
            string note = String.Join("\n", new[] { runType, parent, child.ToString(), install, app, save }) + "\n";
            File.WriteAllText(Path.Combine(app, "fixture-" + parent + ".txt"), note, new UTF8Encoding(false));
            Console.WriteLine("BLUE_MAPID_LAB_COMPILED_FIXTURE:" + runType);
            return 0;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine("BLUE_MAPID_LAB_FIXTURE_REFUSED: " + error.Message);
            return 18;
        }
    }
}
