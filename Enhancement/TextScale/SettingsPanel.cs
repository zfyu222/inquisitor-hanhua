using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Globalization;

internal sealed class SettingsPanel : Form
{
    private readonly NumericUpDown scale = new NumericUpDown();
    private readonly NumericUpDown step = new NumericUpDown();
    private readonly Label status = new Label();
    private readonly Label message = new Label();
    private readonly Button apply = new Button();
    private readonly Button restore = new Button();
    private readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    private bool busy;
    private string patchState;

    [STAThread]
    private static void Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new SettingsPanel());
    }

    public SettingsPanel()
    {
        Text = "Inquisitor 体验优化";
        AutoScaleMode = AutoScaleMode.Dpi;
        Font = new Font("Microsoft YaHei UI", 10);
        ClientSize = new Size(398, 286);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;

        status.Location = new Point(24, 20);
        status.Size = new Size(350, 26);
        status.Text = "正在检查安装状态…";
        var label = new Label { Text = "启动字号（倍）", AutoSize = true, Location = new Point(24, 62) };
        var stepLabel = new Label { Text = "每次调整（倍）", AutoSize = true, Location = new Point(24, 103) };
        scale.Location = new Point(228, 59);
        scale.Width = 143;
        scale.DecimalPlaces = 2;
        scale.Minimum = 1;
        scale.Maximum = 3;
        scale.Increment = 0.05m;
        scale.Value = 1m;
        step.Location = new Point(228, 100);
        step.Width = 143;
        step.DecimalPlaces = 2;
        step.Minimum = 0.01m;
        step.Maximum = 1m;
        step.Increment = 0.01m;
        step.Value = 0.20m;
        message.Location = new Point(24, 146);
        message.Size = new Size(350, 70);
        message.Text = "请退出游戏后安装或卸载。\r\n已安装时可点击「安装补丁」应用新设置。";
        apply.SetBounds(24, 226, 163, 35);
        apply.Text = "安装补丁";
        restore.SetBounds(208, 226, 163, 35);
        restore.Text = "卸载补丁";
        apply.Click += async delegate { await ChangeScale((int)(scale.Value * 100), (int)(step.Value * 100), false); };
        restore.Click += async delegate { await ChangeScale(100, 20, true); };
        Shown += async delegate { await RefreshStatusOnOpen(); };
        AcceptButton = apply;
        Controls.AddRange(new Control[] { status, label, scale, stepLabel, step, message, apply, restore });
    }

    private sealed class Selection
    {
        public Selection() { }
        public int percent { get; set; }
        public int step { get; set; }
        public string state { get; set; }
    }

    private void SetBusy(bool value)
    {
        busy = value;
        scale.Enabled = step.Enabled = apply.Enabled = !value && patchState != "missing_game";
        restore.Enabled = apply.Enabled && patchState != "not_installed";
        UseWaitCursor = value;
    }

    private async Task RefreshStatus(bool loadPreferences)
    {
        var result = await Task.Run(() => new JavaScriptSerializer().Deserialize<Selection>(
            RunInstaller("status", 100, 20)));
        patchState = result.state;
        if (loadPreferences)
        {
            scale.Value = result.percent / 100m;
            step.Value = result.step / 100m;
        }
        switch (patchState)
        {
            case "installed": status.Text = "当前状态　已安装"; break;
            case "not_installed": status.Text = "当前状态　未安装"; break;
            case "legacy": status.Text = "当前状态　已安装旧版"; break;
            case "missing_game": status.Text = "当前状态　未找到游戏"; break;
            default: status.Text = "当前状态　无法确认安装状态"; break;
        }
    }

    private async Task RefreshStatusOnOpen()
    {
        SetBusy(true);
        try
        {
            await RefreshStatus(true);
        }
        catch (Exception error)
        {
            patchState = "unknown";
            status.Text = "当前状态　无法确认安装状态";
            message.Text = error.Message;
        }
        finally { SetBusy(false); }
    }

    private async Task ChangeScale(int value, int increment, bool reset)
    {
        SetBusy(true);
        bool changed = false;
        try
        {
            await Task.Run(() => RunInstaller(reset ? "restore" : "apply", value, increment));
            changed = true;
            message.Text = reset ? "已卸载体验优化，保留主汉化和字号偏好。" :
                "已安装。启动游戏后按 F10 缩小，按 F11 放大。";
        }
        catch (Exception error) { message.Text = error.Message; }
        try { await RefreshStatus(changed); }
        catch (Exception error)
        {
            patchState = "unknown";
            status.Text = "当前状态　无法确认安装状态";
            message.Text = error.Message;
        }
        finally { SetBusy(false); }
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        e.Cancel = busy;
        base.OnFormClosing(e);
    }

    private string RunInstaller(string action, int value, int increment)
    {
        string script = Path.Combine(root, "Inquisitor体验优化", "Settings.ps1");
        string shell = Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe");
        var utf8 = new UTF8Encoding(false);
        var settings = new ProcessStartInfo
        {
            FileName = shell,
            Arguments = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File \"" + script +
                "\" -Action " + action +
                " -Percent " + value.ToString(CultureInfo.InvariantCulture) +
                " -Step " + increment.ToString(CultureInfo.InvariantCulture),
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            StandardOutputEncoding = utf8,
            WorkingDirectory = root
        };
        using (var process = Process.Start(settings))
        {
            string output = process.StandardOutput.ReadToEnd().Trim();
            process.WaitForExit();
            if (process.ExitCode != 0)
                throw new InvalidOperationException(output.Length > 0 ? output : "读取或修改补丁状态失败。");
            return output;
        }
    }
}
