using System;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;

internal static class BlueMapIDLabWindow
{
    private const string WindowTitle = "Pokemon Blue - MapID Lab Viagens";

    [STAThread]
    private static int Main(string[] args)
    {
        BlueMapIDLabSetup.EnableLongScratchPaths();
        if (args.Length != 0) return BlueMapIDLabSetup.Main(args);
        return Run(() => BlueMapIDLabSetup.Main(new string[0]));
    }

    internal static int Run(Func<int> setup)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        int code = 17;
        bool working = true;
        using (var form = new Form {
            Text = WindowTitle, ClientSize = new Size(660, 285),
            StartPosition = FormStartPosition.CenterScreen, FormBorderStyle = FormBorderStyle.FixedSingle,
            MaximizeBox = false, AutoScaleMode = AutoScaleMode.Font
        })
        {
            var title = new Label { Left = 28, Top = 24, Width = 600, Height = 34,
                Font = new Font("Segoe UI", 15), Text = "Preparando sua instalação..." };
            var status = new Label { Left = 28, Top = 70, Width = 604, Height = 96,
                Font = new Font("Segoe UI", 10), Text = "Verificando a instalação e os arquivos do projeto..." };
            var bar = new ProgressBar { Left = 24, Top = 188, Width = 612, Height = 19,
                Style = ProgressBarStyle.Marquee, MarqueeAnimationSpeed = 30 };
            var close = new Button { Left = 532, Top = 226, Width = 104, Height = 28,
                Text = "Fechar", Visible = false };
            form.Controls.AddRange(new Control[] { title, status, bar, close });
            close.Click += (sender, e) => form.Close();
            form.FormClosing += (sender, e) => {
                if (working && e.CloseReason == CloseReason.UserClosing)
                {
                    e.Cancel = true;
                    status.Text = "A preparação ainda está em andamento. Aguarde antes de fechar.";
                }
            };
            form.Shown += async (sender, e) => {
                string finalMessage = null;
                bool opened = false;
                bool desktopLink = false;
                var originalOut = Console.Out;
                var originalError = Console.Error;
                try
                {
                    using (var watcher = new LineWriter(line => {
                        if (line.StartsWith("MAPID_SETUP_DESKTOP_LINK_OK ", StringComparison.Ordinal)) desktopLink = true;
                        if (line.StartsWith("MAPID_SETUP_GAME_STARTED ", StringComparison.Ordinal)) opened = true;
                        if (line.StartsWith("BLUE_MAPID_SETUP_REFUSED: ", StringComparison.Ordinal))
                            finalMessage = line.Substring("BLUE_MAPID_SETUP_REFUSED: ".Length);
                        string stage = StageMessage(line);
                        if (stage != null && !form.IsDisposed && form.IsHandleCreated)
                        {
                            try { form.BeginInvoke((Action)(() => { if (working) status.Text = stage; })); }
                            catch (InvalidOperationException) { }
                        }
                    }))
                    {
                        Console.SetOut(watcher);
                        Console.SetError(watcher);
                        try { code = await Task.Run(setup); }
                        finally { Console.SetOut(originalOut); Console.SetError(originalError); }
                    }
                }
                catch (Exception ex) { finalMessage = ex.Message; code = 17; }
                working = false;
                if (opened && code == 0) { form.Close(); return; }
                title.Text = code == 0 ? "Instalação concluída" : "Não foi possível concluir";
                status.Text = code == 0 ?
                    (desktopLink ? "Use o atalho Pokemon Blue - MapID Lab na área de trabalho." :
                                   "Não foi possível criar o atalho. Você ainda pode abrir o jogo por este arquivo.") :
                    (finalMessage ?? "A preparação encontrou um erro.");
                bar.Style = ProgressBarStyle.Continuous;
                bar.Value = code == 0 ? 100 : 0;
                close.Visible = true;
                close.Focus();
                form.AcceptButton = close;
            };
            Application.Run(form);
        }
        return code;
    }

    private static string StageMessage(string line)
    {
        if (line.StartsWith("MAPID_SETUP_OFFICIAL_INPUTS_ACQUIRED", StringComparison.Ordinal))
            return "Fontes oficiais verificadas. Montando os mapas.";
        if (line.StartsWith("MAPID_SETUP_SHARED_RECIPE_990_STAGED", StringComparison.Ordinal))
            return "Mapas montados. Preparando a compilação.";
        if (line.StartsWith("MAPID_SETUP_RUNTIME_COMPILED_NO_QA", StringComparison.Ordinal))
            return "Jogo compilado. Verificando a instalação.";
        if (line.StartsWith("MAPID_SETUP_RUNTIME_TRANSACTION_OK", StringComparison.Ordinal))
            return "Instalação verificada. Limpando arquivos temporários.";
        return line.StartsWith("[MapID Lab] ", StringComparison.Ordinal) ? line.Substring("[MapID Lab] ".Length) : null;
    }

    private sealed class LineWriter : TextWriter
    {
        private readonly Action<string> receive;
        internal LineWriter(Action<string> receiveLine) { receive = receiveLine; }
        public override System.Text.Encoding Encoding { get { return System.Text.Encoding.UTF8; } }
        public override void WriteLine(string value) { if (value != null) receive(value); }
    }
}
