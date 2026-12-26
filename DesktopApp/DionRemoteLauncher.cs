using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("Dion Remote")]
[assembly: AssemblyDescription("Dion Remote self-hosted launcher and installer (based on RustDesk 1.5.5, AGPL-3.0)")]
[assembly: AssemblyCompany("Dion Creative")]
[assembly: AssemblyProduct("Dion Remote")]
[assembly: AssemblyCopyright("Dion Creative - AGPL-3.0")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

internal static class DionRemoteApp
{
    internal const string AppNameEn = "Dion Remote";
    internal const string AppNameAr = "دايون ريموت";
    internal const string ServerHost = "remote.dion.sy";
    internal const string RelayServer = "remote.dion.sy:21117";
    internal const string ApiServer = "https://remote.dion.sy";
    internal const string ServerPubKey = "xv2DpAyRHpPn0BzEw3pSdVmJyUUbbEzs6L251GH6r4k=";
    // Exact RustDesk 1.5.5 src/custom_server.rs config token for remote.dion.sy
    internal const string ConfigToken = "0nI3ETMxIjO5NnLu9Wak5SZ09WblJnI6ISehxWZyJCLik3cu42bpRmLlR3btVmcv8iOzBHd0hmI6ISawFmIsISPrRjc2g0RxUjMMZzc6VkYiVVV5pUbWR2UwNzdFpnQw4GUwhkU5FEcEJjd4JiOikXZrJCLik3cu42bpRmLlR3btVmciojI0N3boJye";
    internal const string EngineSha256 = "24102101febd3cecd44a31b015c36221bb21bd5369a580435252b43353888cd9";
    internal const string EngineResourceName = "DionRemote.Engine.exe";
    internal const string WordmarkLightRes = "DionRemote.wordmark-navy.png";
    internal const string WordmarkDarkRes = "DionRemote.wordmark-white.png";
    internal const string IconRes = "DionRemote.app.ico";

    [STAThread]
    private static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);

        if (args.Length > 0 && string.Equals(args[0], "--install-now", StringComparison.OrdinalIgnoreCase))
        {
            var form = new MainForm(autoInstall: true);
            Application.Run(form);
            return;
        }
        Application.Run(new MainForm(autoInstall: false));
    }

    internal static bool IsAdmin()
    {
        using (var id = WindowsIdentity.GetCurrent())
        {
            var p = new WindowsPrincipal(id);
            return p.IsInRole(WindowsBuiltInRole.Administrator);
        }
    }

    internal static string ComputeSha256(string filePath)
    {
        using (var sha = SHA256.Create())
        using (var fs = File.OpenRead(filePath))
        {
            var hash = sha.ComputeHash(fs);
            var chars = new char[hash.Length * 2];
            const string hex = "0123456789abcdef";
            for (int i = 0; i < hash.Length; i++)
            {
                chars[i * 2] = hex[hash[i] >> 4];
                chars[i * 2 + 1] = hex[hash[i] & 0x0f];
            }
            return new string(chars);
        }
    }

    internal static void ExtractVerifiedEngine(string targetPath)
    {
        var dir = Path.GetDirectoryName(targetPath);
        if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
        {
            Directory.CreateDirectory(dir);
        }

        if (File.Exists(targetPath))
        {
            try
            {
                if (string.Equals(ComputeSha256(targetPath), EngineSha256, StringComparison.OrdinalIgnoreCase))
                {
                    return;
                }
            }
            catch
            {
                // Target may be locked or corrupted; re-extract cleanly to temp path below
            }
        }

        var tmp = targetPath + ".tmp";
        var asm = Assembly.GetExecutingAssembly();
        using (var stream = asm.GetManifestResourceStream(EngineResourceName))
        {
            if (stream == null)
            {
                throw new InvalidOperationException("Embedded remote engine resource is missing.");
            }
            using (var outFs = File.Create(tmp))
            {
                stream.CopyTo(outFs);
            }
        }

        var actual = ComputeSha256(tmp);
        if (!string.Equals(actual, EngineSha256, StringComparison.OrdinalIgnoreCase))
        {
            File.Delete(tmp);
            throw new InvalidOperationException("Engine SHA-256 verification failed.");
        }

        if (File.Exists(targetPath))
        {
            File.Delete(targetPath);
        }
        File.Move(tmp, targetPath);
    }

    internal static void CreateShortcut(string linkPath, string targetPath, string arguments, string iconPath, string description)
    {
        var shellType = Type.GetTypeFromProgID("WScript.Shell");
        if (shellType == null) return;
        dynamic shell = Activator.CreateInstance(shellType);
        dynamic shortcut = shell.CreateShortcut(linkPath);
        shortcut.TargetPath = targetPath;
        shortcut.Arguments = arguments;
        shortcut.WorkingDirectory = Path.GetDirectoryName(targetPath);
        if (File.Exists(iconPath))
        {
            shortcut.IconLocation = iconPath + ",0";
        }
        shortcut.Description = description;
        shortcut.Save();
    }

    internal static Icon LoadEmbeddedIcon()
    {
        var asm = Assembly.GetExecutingAssembly();
        using (var s = asm.GetManifestResourceStream(IconRes))
        {
            return s != null ? new Icon(s) : SystemIcons.Application;
        }
    }

    internal static Image LoadEmbeddedImage(string resourceName)
    {
        var asm = Assembly.GetExecutingAssembly();
        using (var s = asm.GetManifestResourceStream(resourceName))
        {
            return s != null ? Image.FromStream(s) : null;
        }
    }

    internal static string WriteBrandIcon(string dir)
    {
        Directory.CreateDirectory(dir);
        var icoPath = Path.Combine(dir, "dion-remote.ico");
        var asm = Assembly.GetExecutingAssembly();
        using (var s = asm.GetManifestResourceStream(IconRes))
        {
            if (s != null)
            {
                using (var fs = File.Create(icoPath))
                {
                    s.CopyTo(fs);
                }
            }
        }
        return icoPath;
    }

    internal sealed class MainForm : Form
    {
        private bool isArabic = true;
        private bool isDark = false;
        private bool isBusy = false;

        private readonly PictureBox picWordmark;
        private readonly Button btnLang;
        private readonly Button btnTheme;
        private readonly Label lblTitle;
        private readonly Label lblSubtitle;
        private readonly Panel cardServer;
        private readonly Label lblServerHead;
        private readonly Label lblHostValue;
        private readonly Label lblStatus;
        private readonly Button btnQuick;
        private readonly Button btnInstall;
        private readonly Button btnPortal;
        private readonly Label lblFooter;
        private readonly ProgressBar progressBar;

        private Image wordmarkLight;
        private Image wordmarkDark;

        internal MainForm(bool autoInstall)
        {
            Icon = LoadEmbeddedIcon();
            wordmarkLight = LoadEmbeddedImage(WordmarkLightRes);
            wordmarkDark = LoadEmbeddedImage(WordmarkDarkRes);

            Text = "دايون ريموت · Dion Remote";
            ClientSize = new Size(460, 468);
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;

            picWordmark = new PictureBox
            {
                Location = new Point(24, 20),
                Size = new Size(162, 44),
                SizeMode = PictureBoxSizeMode.Zoom,
                BackColor = Color.Transparent
            };

            btnTheme = new Button
            {
                Location = new Point(342, 24),
                Size = new Size(44, 34),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 9f, FontStyle.Bold)
            };
            btnTheme.FlatAppearance.BorderSize = 1;
            btnTheme.Click += (s, e) => { isDark = !isDark; ApplyAppearance(); };

            btnLang = new Button
            {
                Location = new Point(392, 24),
                Size = new Size(44, 34),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 9f, FontStyle.Bold)
            };
            btnLang.FlatAppearance.BorderSize = 1;
            btnLang.Click += (s, e) => { isArabic = !isArabic; ApplyLanguage(); };

            lblTitle = new Label
            {
                Location = new Point(24, 82),
                Size = new Size(412, 38),
                Font = new Font("Segoe UI", 20f, FontStyle.Bold),
                TextAlign = ContentAlignment.MiddleRight
            };

            lblSubtitle = new Label
            {
                Location = new Point(24, 120),
                Size = new Size(412, 26),
                Font = new Font("Segoe UI", 10.5f, FontStyle.Regular),
                TextAlign = ContentAlignment.MiddleRight
            };

            cardServer = new Panel
            {
                Location = new Point(24, 160),
                Size = new Size(412, 74)
            };
            cardServer.Paint += (s, e) =>
            {
                var borderColor = isDark ? Color.FromArgb(57, 57, 57) : Color.FromArgb(218, 218, 218);
                using (var pen = new Pen(borderColor, 1))
                {
                    e.Graphics.DrawRectangle(pen, 0, 0, cardServer.Width - 1, cardServer.Height - 1);
                }
            };

            lblServerHead = new Label
            {
                Location = new Point(14, 10),
                Size = new Size(384, 22),
                Font = new Font("Segoe UI", 9f, FontStyle.Bold),
                TextAlign = ContentAlignment.MiddleRight
            };

            lblHostValue = new Label
            {
                Location = new Point(14, 34),
                Size = new Size(384, 26),
                Font = new Font("Consolas", 10f, FontStyle.Regular),
                Text = "remote.dion.sy  ·  relay :21117  ·  TLS 443",
                TextAlign = ContentAlignment.MiddleLeft
            };

            cardServer.Controls.Add(lblServerHead);
            cardServer.Controls.Add(lblHostValue);

            btnQuick = new Button
            {
                Location = new Point(24, 252),
                Size = new Size(412, 48),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 11f, FontStyle.Bold)
            };
            btnQuick.FlatAppearance.BorderSize = 0;
            btnQuick.Click += async (s, e) => await RunQuickSupportAsync();

            btnInstall = new Button
            {
                Location = new Point(24, 310),
                Size = new Size(412, 46),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 10.5f, FontStyle.Bold)
            };
            btnInstall.FlatAppearance.BorderSize = 1;
            btnInstall.Click += async (s, e) => await RunFullInstallAsync();

            progressBar = new ProgressBar
            {
                Location = new Point(24, 368),
                Size = new Size(412, 6),
                Style = ProgressBarStyle.Marquee,
                Visible = false
            };

            lblStatus = new Label
            {
                Location = new Point(24, 380),
                Size = new Size(412, 26),
                Font = new Font("Segoe UI", 9.5f, FontStyle.Regular),
                TextAlign = ContentAlignment.MiddleCenter
            };

            btnPortal = new Button
            {
                Location = new Point(24, 412),
                Size = new Size(160, 32),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 8.5f, FontStyle.Regular)
            };
            btnPortal.FlatAppearance.BorderSize = 1;
            btnPortal.Click += (s, e) =>
            {
                try { Process.Start(new ProcessStartInfo(ApiServer) { UseShellExecute = true }); }
                catch { }
            };

            lblFooter = new Label
            {
                Location = new Point(194, 412),
                Size = new Size(242, 32),
                Font = new Font("Segoe UI", 8f, FontStyle.Regular),
                TextAlign = ContentAlignment.MiddleRight,
                Text = "RustDesk 1.5.5 · AGPL-3.0"
            };

            Controls.Add(picWordmark);
            Controls.Add(btnTheme);
            Controls.Add(btnLang);
            Controls.Add(lblTitle);
            Controls.Add(lblSubtitle);
            Controls.Add(cardServer);
            Controls.Add(btnQuick);
            Controls.Add(btnInstall);
            Controls.Add(progressBar);
            Controls.Add(lblStatus);
            Controls.Add(btnPortal);
            Controls.Add(lblFooter);

            ApplyAppearance();
            ApplyLanguage();

            if (autoInstall)
            {
                Shown += async (s, e) => await RunFullInstallAsync();
            }
        }

        private void ApplyAppearance()
        {
            // Dion Creative 1.7.0 Light & Dark tokens
            var canvas = isDark ? Color.FromArgb(10, 10, 12) : Color.FromArgb(250, 250, 250);
            var surface = isDark ? Color.FromArgb(23, 23, 23) : Color.FromArgb(255, 255, 255);
            var text = isDark ? Color.FromArgb(245, 245, 245) : Color.FromArgb(23, 23, 23);
            var muted = isDark ? Color.FromArgb(181, 181, 181) : Color.FromArgb(82, 82, 82);
            var borderCtrl = isDark ? Color.FromArgb(144, 144, 144) : Color.FromArgb(115, 115, 115);
            var action = isDark ? Color.FromArgb(242, 242, 242) : Color.FromArgb(23, 23, 23);
            var actionText = isDark ? Color.FromArgb(23, 23, 23) : Color.FromArgb(255, 255, 255);

            BackColor = canvas;
            picWordmark.Image = isDark ? wordmarkDark : wordmarkLight;

            lblTitle.ForeColor = text;
            lblSubtitle.ForeColor = muted;
            cardServer.BackColor = surface;
            lblServerHead.ForeColor = muted;
            lblHostValue.ForeColor = text;
            lblStatus.ForeColor = muted;
            lblFooter.ForeColor = muted;

            btnQuick.BackColor = action;
            btnQuick.ForeColor = actionText;

            btnInstall.BackColor = surface;
            btnInstall.ForeColor = text;
            btnInstall.FlatAppearance.BorderColor = borderCtrl;

            btnLang.BackColor = surface;
            btnLang.ForeColor = text;
            btnLang.FlatAppearance.BorderColor = borderCtrl;

            btnTheme.BackColor = surface;
            btnTheme.ForeColor = text;
            btnTheme.FlatAppearance.BorderColor = borderCtrl;
            btnTheme.Text = isDark ? "L" : "D";

            btnPortal.BackColor = surface;
            btnPortal.ForeColor = text;
            btnPortal.FlatAppearance.BorderColor = borderCtrl;

            cardServer.Invalidate();
        }

        private void ApplyLanguage()
        {
            var align = isArabic ? ContentAlignment.MiddleRight : ContentAlignment.MiddleLeft;
            lblTitle.TextAlign = align;
            lblSubtitle.TextAlign = align;
            lblServerHead.TextAlign = align;
            lblFooter.TextAlign = isArabic ? ContentAlignment.MiddleRight : ContentAlignment.MiddleRight;

            if (isArabic)
            {
                btnLang.Text = "EN";
                lblTitle.Text = "دايون ريموت";
                lblSubtitle.Text = "تحكم سريع ومجاني بالكامل";
                lblServerHead.Text = "خادم الاتصال المشفّر";
                btnQuick.Text = "دعم سريع";
                btnInstall.Text = "تنصيب دائم";
                btnPortal.Text = "بوابة الويب";
                if (!isBusy) lblStatus.Text = "جاهز للتشغيل المباشر";
            }
            else
            {
                btnLang.Text = "ع";
                lblTitle.Text = "Dion Remote";
                lblSubtitle.Text = "Fast free remote desktop";
                lblServerHead.Text = "Encrypted relay server";
                btnQuick.Text = "Quick support";
                btnInstall.Text = "Install service";
                btnPortal.Text = "Web portal";
                if (!isBusy) lblStatus.Text = "Ready to launch";
            }
        }

        private void SetBusy(bool busy, string message, bool isError = false)
        {
            isBusy = busy;
            btnQuick.Enabled = !busy;
            btnInstall.Enabled = !busy;
            progressBar.Visible = busy;
            lblStatus.Text = message;
            if (isError)
            {
                lblStatus.ForeColor = isDark ? Color.FromArgb(255, 164, 173) : Color.FromArgb(174, 53, 67);
            }
            else
            {
                lblStatus.ForeColor = isDark ? Color.FromArgb(113, 223, 171) : Color.FromArgb(17, 99, 68);
            }
        }

        private async Task RunQuickSupportAsync()
        {
            if (isBusy) return;
            SetBusy(true, isArabic ? "جارٍ تجهيز الدعم..." : "Preparing quick support...");
            try
            {
                await Task.Run(() =>
                {
                    // Short path keeps filename below Windows MAX_PATH (260 chars)
                    var baseDir = Path.Combine(
                        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                        "DR"
                    );
                    var engineExe = Path.Combine(baseDir, "DionRemote--" + ConfigToken + ".exe");
                    ExtractVerifiedEngine(engineExe);

                    var psi = new ProcessStartInfo(engineExe)
                    {
                        WorkingDirectory = baseDir,
                        UseShellExecute = true
                    };
                    Process.Start(psi);
                });

                SetBusy(false, isArabic ? "تم فتح البرنامج" : "Client launched");
            }
            catch (Exception ex)
            {
                SetBusy(false, (isArabic ? "فشل التشغيل: " : "Launch failed: ") + ex.Message, isError: true);
            }
        }

        private async Task RunFullInstallAsync()
        {
            if (isBusy) return;

            if (!IsAdmin())
            {
                try
                {
                    var selfExe = Application.ExecutablePath;
                    var elevate = new ProcessStartInfo(selfExe, "--install-now")
                    {
                        Verb = "runas",
                        UseShellExecute = true
                    };
                    Process.Start(elevate);
                    Close();
                    return;
                }
                catch
                {
                    SetBusy(false, isArabic ? "أُلغي تصريح المسؤول" : "Admin prompt cancelled", isError: true);
                    return;
                }
            }

            SetBusy(true, isArabic ? "جارٍ التنصيب والإعداد..." : "Installing service...");
            try
            {
                await Task.Run(() =>
                {
                    var baseDir = Path.Combine(
                        Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),
                        "DionRemote"
                    );
                    var engineExe = Path.Combine(baseDir, "DionRemote-Engine.exe");
                    ExtractVerifiedEngine(engineExe);
                    var icoPath = WriteBrandIcon(baseDir);

                    var installPsi = new ProcessStartInfo(engineExe, "--silent-install")
                    {
                        WorkingDirectory = baseDir,
                        UseShellExecute = false,
                        CreateNoWindow = true
                    };
                    using (var proc = Process.Start(installPsi))
                    {
                        if (proc == null || !proc.WaitForExit(90000))
                        {
                            throw new TimeoutException("Silent install timed out.");
                        }
                    }

                    // Resolve installed RustDesk binary path
                    var installedExe = Path.Combine(
                        Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
                        "RustDesk",
                        "rustdesk.exe"
                    );
                    if (!File.Exists(installedExe))
                    {
                        throw new FileNotFoundException("Installed binary not found.", installedExe);
                    }

                    // Apply exact verified server config token while elevated (core_main.rs:502)
                    var cfgPsi = new ProcessStartInfo(installedExe, "--config " + ConfigToken)
                    {
                        WorkingDirectory = Path.GetDirectoryName(installedExe),
                        UseShellExecute = false,
                        CreateNoWindow = true
                    };
                    using (var cfgProc = Process.Start(cfgPsi))
                    {
                        if (cfgProc != null) cfgProc.WaitForExit(20000);
                    }

                    // Create Dion Remote branded desktop & start menu shortcuts
                    var desktopLink = Path.Combine(
                        Environment.GetFolderPath(Environment.SpecialFolder.CommonDesktopDirectory),
                        "Dion Remote.lnk"
                    );
                    CreateShortcut(desktopLink, installedExe, "", icoPath, "Dion Remote (remote.dion.sy)");

                    var startMenuDir = Path.Combine(
                        Environment.GetFolderPath(Environment.SpecialFolder.CommonPrograms),
                        "Dion Remote"
                    );
                    Directory.CreateDirectory(startMenuDir);
                    CreateShortcut(
                        Path.Combine(startMenuDir, "Dion Remote.lnk"),
                        installedExe,
                        "",
                        icoPath,
                        "Dion Remote (remote.dion.sy)"
                    );

                    // Launch configured app immediately
                    Process.Start(new ProcessStartInfo(installedExe)
                    {
                        WorkingDirectory = Path.GetDirectoryName(installedExe),
                        UseShellExecute = true
                    });
                });

                SetBusy(false, isArabic ? "اكتمل التنصيب بنجاح" : "Installation completed");
            }
            catch (Exception ex)
            {
                SetBusy(false, (isArabic ? "فشل التنصيب: " : "Install failed: ") + ex.Message, isError: true);
            }
        }
    }
}
