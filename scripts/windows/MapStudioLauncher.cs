using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Windows.Forms;

internal static class MapStudioLauncher {
    private static readonly string Local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    private static readonly string DefaultInstallation = Path.Combine(Local, "PokemonBlueDessastreParadoxal");

    [STAThread]
    private static int Main(string[] args) {
        bool check = args.Contains("--self-test");
        try {
            var forwarded = new List<string>();
            string installation = null;
            string report = null;
            for (int i = 0; i < args.Length; i++) {
                if (args[i] == "--installation" || args[i] == "--self-test") {
                    if (i + 1 >= args.Length) throw new ArgumentException("Informe o caminho depois de " + args[i]);
                    string value = Path.GetFullPath(args[i + 1]);
                    if (args[i] == "--installation") installation = value;
                    else report = value;
                    i++;
                } else forwarded.Add(args[i]);
            }
            installation = installation ?? FindInstallation();
            if (!IsInstallation(installation) && report == null) {
                using (var picker = new FolderBrowserDialog {
                    Description = "Selecione a pasta do Blue-Story que contém as pastas game e tools.",
                    ShowNewFolderButton = false
                }) {
                    if (picker.ShowDialog() != DialogResult.OK) return 1;
                    installation = picker.SelectedPath;
                }
            }
            if (!IsInstallation(installation))
                throw new InvalidOperationException("Nenhuma instalação do Blue-Story foi encontrada em " + installation);
            string python = FindPython(installation);
            string editor = ExtractEditor();
            var arguments = new List<string> {
                Path.Combine(editor, "scripts", "regions", "johto_map_editor.py"),
                "--project-dir", installation
            };
            if (report != null) arguments.Add("--help");
            arguments.AddRange(forwarded);
            Console.WriteLine("Blue Map Studio | " + installation);
            Console.WriteLine("Mantenha esta janela aberta enquanto estiver editando.");
            var start = new ProcessStartInfo {
                FileName = python,
                Arguments = String.Join(" ", arguments.Select(Quote)),
                WorkingDirectory = editor,
                UseShellExecute = false
            };
            using (var child = Process.Start(start)) {
                child.WaitForExit();
                if (child.ExitCode != 0)
                    throw new InvalidOperationException("O editor encerrou com o código " + child.ExitCode + ". Confira a mensagem nesta janela.");
            }
            if (report != null) File.WriteAllText(report, installation + Environment.NewLine + python);
            return 0;
        } catch (Exception error) {
            Console.Error.WriteLine(error.Message);
            if (!check) MessageBox.Show(error.Message, "Blue Map Studio", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    private static bool IsInstallation(string path) {
        return File.Exists(Path.Combine(path, "game", "Data", "Tilesets.rxdata"));
    }

    private static string FindInstallation() {
        var folder = new DirectoryInfo(AppDomain.CurrentDomain.BaseDirectory);
        for (int depth = 0; depth < 3 && folder != null; depth++, folder = folder.Parent) {
            string root = folder.FullName;
            if (IsInstallation(root) && File.Exists(Path.Combine(root, "scripts", "install_game.py")))
                return root;
        }
        return DefaultInstallation;
    }

    private static string FindPython(string installation) {
        string tools = Path.Combine(installation, "tools");
        if (Directory.Exists(tools)) {
            var pythons = Directory.GetDirectories(tools, "python-*")
                .Select(folder => new {
                    Path = Path.Combine(folder, "python.exe"),
                    Version = ParseVersion(Path.GetFileName(folder).Substring("python-".Length))
                })
                .Where(candidate => File.Exists(candidate.Path))
                .OrderByDescending(candidate => candidate.Version);
            foreach (var candidate in pythons) return candidate.Path;
        }
        throw new InvalidOperationException("O Python portátil do Blue-Story está ausente. Abra o Blue-Story para concluir a instalação.");
    }

    private static Version ParseVersion(string name) {
        Version version;
        return Version.TryParse(name, out version) ? version : new Version();
    }

    private static string ExtractEditor() {
        using (var resource = Assembly.GetExecutingAssembly().GetManifestResourceStream("MapStudio.zip")) {
            if (resource == null) throw new InvalidOperationException("O pacote do editor está ausente.");
            byte[] checksum;
            using (var sha = SHA256.Create()) checksum = sha.ComputeHash(resource);
            string root = Path.Combine(Local, "BlueMapStudio", "code");
            string destination = Path.Combine(root, BitConverter.ToString(checksum).Replace("-", "").ToLowerInvariant());
            string marker = Path.Combine(destination, "web", "johto-map-editor.html");
            if (File.Exists(marker)) return destination;
            Directory.CreateDirectory(root);
            string staging = Path.Combine(root, "extraindo-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(staging);
            try {
                resource.Position = 0;
                using (var archive = new ZipArchive(resource, ZipArchiveMode.Read, true))
                    archive.ExtractToDirectory(staging);
                try { Directory.Move(staging, destination); }
                catch (IOException) { if (!File.Exists(marker)) throw; }
            } finally {
                if (Directory.Exists(staging)) Directory.Delete(staging, true);
            }
            if (!File.Exists(marker)) throw new InvalidOperationException("O pacote não contém a interface do editor.");
            return destination;
        }
    }

    private static string Quote(string value) {
        return "\"" + Regex.Replace(value, @"(\\*)(""|$)", match => {
            string slashes = match.Groups[1].Value;
            return slashes + slashes + (match.Groups[2].Value == "\"" ? "\\\"" : "");
        }) + "\"";
    }
}
