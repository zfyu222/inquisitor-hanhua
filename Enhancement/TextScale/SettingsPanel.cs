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
    private readonly Button defaults = new Button();
    private readonly Button uninstall = new Button();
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
        ClientSize = new Size(434, 354);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;

        status.Location = new Point(24, 20);
        status.Size = new Size(386, 26);
        status.Text = "正在检查安装状态…";
        var label = new Label { Text = "启动字号（倍）", AutoSize = true, Location = new Point(24, 62) };
        var stepLabel = new Label { Text = "每次调整（倍）", AutoSize = true, Location = new Point(24, 103) };
        scale.Location = new Point(267, 59);
        scale.Width = 143;
        scale.DecimalPlaces = 2;
        scale.Minimum = 1;
        scale.Maximum = 3;
        scale.Increment = 0.05m;
        scale.Value = 1m;
        step.Location = new Point(267, 100);
        step.Width = 143;
        step.DecimalPlaces = 2;
        step.Minimum = 0.01m;
        step.Maximum = 1m;
        step.Increment = 0.01m;
        step.Value = 0.20m;
        var shortcuts = new Label
        {
            Location = new Point(24, 145),
            Size = new Size(386, 78)
        };
        Action updateShortcuts = () =>
        {
            string increment = step.Value.ToString("0.##", CultureInfo.InvariantCulture);
            shortcuts.Text = "重要说明\r\n" +
                "游戏中，按一下 F11 放大 " + increment + " 倍，按一下 F10 缩小 " + increment + " 倍。\r\n" +
                "可以按多次，每按一次，对话框文字大小都会实时刷新。";
        };
        step.ValueChanged += delegate { updateShortcuts(); };
        updateShortcuts();
        message.Location = new Point(24, 230);
        message.Size = new Size(386, 64);
        message.Text = "请退出游戏后修改设置、安装或卸载。";
        apply.SetBounds(24, 300, 122, 35);
        apply.Text = "安装补丁";
        defaults.SetBounds(156, 300, 122, 35);
        defaults.Text = "恢复默认";
        uninstall.SetBounds(288, 300, 122, 35);
        uninstall.Text = "卸载补丁";
        apply.Click += async delegate { await ChangeScale("apply", (int)(scale.Value * 100), (int)(step.Value * 100)); };
        defaults.Click += async delegate { await ChangeScale("defaults", 100, 20); };
        uninstall.Click += async delegate { await ChangeScale("restore", 100, 20); };
        Shown += async delegate { await RefreshStatusOnOpen(); };
        AcceptButton = apply;
        Controls.AddRange(new Control[] { status, label, scale, stepLabel, step, shortcuts, message, apply, defaults, uninstall });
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
        defaults.Enabled = apply.Enabled;
        uninstall.Enabled = apply.Enabled && patchState != "not_installed";
        UseWaitCursor = value;
    }

    private async Task RefreshStatus(bool loadPreferences)
    {
        var result = await Task.Run(() => new JavaScriptSerializer().Deserialize<Selection>(
            RunInstaller("status", 100, 20)));
        patchState = result.state;
        apply.Text = patchState == "installed" ? "应用设置" : "安装补丁";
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

    private async Task ChangeScale(string action, int value, int increment)
    {
        SetBusy(true);
        bool changed = false;
        try
        {
            await Task.Run(() => RunInstaller(action, value, increment));
            changed = true;
            switch (action)
            {
                case "restore": message.Text = "已卸载体验优化，保留主汉化和字号偏好。"; break;
                case "defaults": message.Text = "已恢复默认：启动字号 1.00 倍，步长 0.20 倍。"; break;
                default: message.Text = "设置已应用。"; break;
            }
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
