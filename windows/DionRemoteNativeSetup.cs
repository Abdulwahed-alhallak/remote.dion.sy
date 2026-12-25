using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Principal;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("Dion Remote")]
[assembly: AssemblyDescription("Dion Remote Setup - 100% Dion Creative self-hosted remote desktop (AGPL-3.0)")]
[assembly: AssemblyCompany("Dion Creative")]
[assembly: AssemblyProduct("Dion Remote")]
[assembly: AssemblyCopyright("Dion Creative - based on RustDesk 1.5.5 (AGPL-3.0)")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

internal static class DionRemoteNativeSetup
{
    internal const string BundleResourceName = "DionRemote.NativeBundle.zip";
    internal const string WordmarkLightRes = "DionRemote.wordmark-navy.png";
    internal const string WordmarkDarkRes = "DionRemote.wordmark-white.png";
    internal const string IconRes = "DionRemote.app.ico";
    internal const string AppExeName = "DionRemote.exe";
    internal const string ApiServer = "https://remote.dion.sy";

    [STAThread]
    private static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);

        bool autoInstall = args.Length > 0 && string.Equals(args[0], "--install-now", StringComparison.OrdinalIgnoreCase);
        bool silentInstall = args.Length > 0 && string.Equals(args[0], "--silent-install", StringComparison.OrdinalIgnoreCase);

        if (silentInstall)
        {
            if (!IsAdmin())
            {
                Environment.ExitCode = 5;
                return;
            }
            try
            {
                InstallNativeToProgramFiles();
                Environment.ExitCode = 0;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine(ex.Message);
                Environment.ExitCode = 1;
            }
            return;
        }

        Application.Run(new SetupForm(autoInstall));
    }

    internal static bool IsAdmin()
    {
        using (var id = WindowsIdentity.GetCurrent())
        {
            return new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator);
        }
    }

    internal static string GetInstallDir()
    {
        return Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
            "DionOne",
            "DionRemote"
        );
    }

    internal static string GetPortableDir()
    {
        return Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "DionOne",
            "DionRemote-Portable"
        );
    }

    internal static void ExtractBundle(string targetDir)
    {
        Directory.CreateDirectory(targetDir);
        var tmpZip = Path.Combine(Path.GetTempPath(), "dion-remote-" + Guid.NewGuid().ToString("N") + ".zip");
        try
        {
            var asm = Assembly.GetExecutingAssembly();
            using (var res = asm.GetManifestResourceStream(BundleResourceName))
            {
                if (res == null) throw new InvalidOperationException("Embedded bundle resource missing.");
                using (var fs = File.Create(tmpZip))
                {
                    res.CopyTo(fs);
                }
            }

            using (var archive = ZipFile.OpenRead(tmpZip))
            {
                var fullRoot = Path.GetFullPath(targetDir).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
                foreach (var entry in archive.Entries)
                {
                    var destPath = Path.GetFullPath(Path.Combine(targetDir, entry.FullName));
                    if (!destPath.StartsWith(fullRoot, StringComparison.OrdinalIgnoreCase))
                    {
                        throw new InvalidOperationException("Blocked unsafe archive entry: " + entry.FullName);
                    }
                    if (string.IsNullOrEmpty(entry.Name))
                    {
                        Directory.CreateDirectory(destPath);
                        continue;
                    }
                    Directory.CreateDirectory(Path.GetDirectoryName(destPath));
                    entry.ExtractToFile(destPath, overwrite: true);
                }
            }
        }
        finally
        {
            try { if (File.Exists(tmpZip)) File.Delete(tmpZip); } catch { }
        }
    }

    internal static void StopExistingProcesses(string dir)
    {
        try
        {
            foreach (var p in Process.GetProcessesByName("DionRemote"))
            {
                try
                {
                    if (p.MainModule != null && p.MainModule.FileName.StartsWith(dir, StringComparison.OrdinalIgnoreCase))
                    {
                        p.Kill();
                        p.WaitForExit(5000);
                    }
                }
                catch { }
            }
        }
        catch { }
    }

    internal static void CreateShortcut(string linkPath, string targetPath, string iconPath, string description)
    {
        var shellType = Type.GetTypeFromProgID("WScript.Shell");
        if (shellType == null) return;
        dynamic shell = Activator.CreateInstance(shellType);
        dynamic shortcut = shell.CreateShortcut(linkPath);
        shortcut.TargetPath = targetPath;
        shortcut.WorkingDirectory = Path.GetDirectoryName(targetPath);
        if (File.Exists(iconPath)) shortcut.IconLocation = iconPath + ",0";
        shortcut.Description = description;
        shortcut.Save();
    }

    internal static string InstallNativeToProgramFiles()
    {
        var stageDir = Path.Combine(Path.GetTempPath(), "DionRemote-Stage-" + Guid.NewGuid().ToString("N"));
        try
        {
            // Extract to staging dir so DionRemote.exe --silent-install copies cleanly into C:\Program Files\DionOne\DionRemote
            ExtractBundle(stageDir);
            var stageExe = Path.Combine(stageDir, AppExeName);
            if (!File.Exists(stageExe))
            {
                throw new FileNotFoundException("Staged executable not found.", stageExe);
            }

            var installDir = GetInstallDir();
            StopExistingProcesses(installDir);

            // Do NOT redirect stdout/stderr: --silent-install launches tray/service children
            // that inherit stdio handles, which would block ReadToEnd() indefinitely.
            var psi = new ProcessStartInfo(stageExe, "--silent-install")
            {
                WorkingDirectory = stageDir,
                UseShellExecute = false,
                CreateNoWindow = true
            };
            using (var proc = Process.Start(psi))
            {
                if (proc == null) throw new InvalidOperationException("Failed to start installer process.");
                if (!proc.WaitForExit(90000))
                {
                    throw new TimeoutException("Installer timed out.");
                }
                if (proc.ExitCode != 0)
                {
                    throw new InvalidOperationException("Installer exited with code " + proc.ExitCode);
                }
            }

            var exePath = Path.Combine(installDir, AppExeName);
            if (!File.Exists(exePath))
            {
                throw new FileNotFoundException("Installed executable not found after install.", exePath);
            }
            var icoPath = Path.Combine(installDir, "dion-remote.ico");
            var stagedIco = Path.Combine(stageDir, "dion-remote.ico");
            if (File.Exists(stagedIco))
            {
                File.Copy(stagedIco, icoPath, overwrite: true);
            }
            var stagedNotice = Path.Combine(stageDir, "NOTICE-DION-REMOTE.txt");
            if (File.Exists(stagedNotice))
            {
                File.Copy(stagedNotice, Path.Combine(installDir, "NOTICE-DION-REMOTE.txt"), overwrite: true);
            }

            var desktopLnk = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.CommonDesktopDirectory),
                "Dion Remote.lnk"
            );
            CreateShortcut(desktopLnk, exePath, icoPath, "Dion Remote (remote.dion.sy)");

            var menuDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.CommonPrograms),
                "Dion Remote"
            );
            Directory.CreateDirectory(menuDir);
            CreateShortcut(Path.Combine(menuDir, "Dion Remote.lnk"), exePath, icoPath, "Dion Remote (remote.dion.sy)");

            return exePath;
        }
        finally
        {
            try { if (Directory.Exists(stageDir)) Directory.Delete(stageDir, true); } catch { }
        }
    }

    internal static Icon LoadEmbeddedIcon()
    {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(IconRes))
        {
            return s != null ? new Icon(s) : SystemIcons.Application;
        }
    }

    internal static Image LoadEmbeddedImage(string resourceName)
    {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(resourceName))
        {
            return s != null ? Image.FromStream(s) : null;
        }
    }

    internal sealed class SetupForm : Form
    {
        private bool isArabic = true;
        private bool isDark = false;
        private bool isBusy = false;

        private readonly PictureBox picWordmark;
        private readonly Button btnTheme;
        private readonly Button btnLang;
        private readonly Label lblTitle;
        private readonly Label lblSubtitle;
        private readonly Panel cardInfo;
        private readonly Label lblInfoHead;
        private readonly Label lblInfoPath;
        private readonly Button btnQuick;
        private readonly Button btnInstall;
        private readonly ProgressBar progressBar;
        private readonly Label lblStatus;
        private readonly Button btnPortal;
        private readonly Label lblFooter;

        private readonly Image wordmarkLight;
        private readonly Image wordmarkDark;

        internal SetupForm(bool autoInstall)
        {
            Icon = LoadEmbeddedIcon();
            wordmarkLight = LoadEmbeddedImage(WordmarkLightRes);
            wordmarkDark = LoadEmbeddedImage(WordmarkDarkRes);

            Text = "دايون ريموت · Dion Remote";
            ClientSize = new Size(468, 468);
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
                Location = new Point(350, 24),
                Size = new Size(44, 34),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 9f, FontStyle.Bold)
            };
            btnTheme.FlatAppearance.BorderSize = 1;
            btnTheme.Click += (s, e) => { isDark = !isDark; ApplyAppearance(); };

            btnLang = new Button
            {
                Location = new Point(400, 24),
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
                Size = new Size(420, 38),
                Font = new Font("Segoe UI", 20f, FontStyle.Bold)
            };

            lblSubtitle = new Label
            {
                Location = new Point(24, 120),
                Size = new Size(420, 26),
                Font = new Font("Segoe UI", 10.5f, FontStyle.Regular)
            };

            cardInfo = new Panel
            {
                Location = new Point(24, 158),
                Size = new Size(420, 76)
            };
            cardInfo.Paint += (s, e) =>
            {
                var border = isDark ? Color.FromArgb(57, 57, 57) : Color.FromArgb(218, 218, 218);
                using (var pen = new Pen(border, 1))
                {
                    e.Graphics.DrawRectangle(pen, 0, 0, cardInfo.Width - 1, cardInfo.Height - 1);
                }
            };

            lblInfoHead = new Label
            {
                Location = new Point(14, 10),
                Size = new Size(392, 22),
                Font = new Font("Segoe UI", 9f, FontStyle.Bold)
            };

            lblInfoPath = new Label
            {
                Location = new Point(14, 36),
                Size = new Size(392, 26),
                Font = new Font("Consolas", 9.5f, FontStyle.Regular),
                Text = @"C:\Program Files\DionOne\DionRemote",
                TextAlign = ContentAlignment.MiddleLeft
            };

            cardInfo.Controls.Add(lblInfoHead);
            cardInfo.Controls.Add(lblInfoPath);

            btnQuick = new Button
            {
                Location = new Point(24, 252),
                Size = new Size(420, 48),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 11f, FontStyle.Bold)
            };
            btnQuick.FlatAppearance.BorderSize = 0;
            btnQuick.Click += async (s, e) => await RunPortableAsync();

            btnInstall = new Button
            {
                Location = new Point(24, 310),
                Size = new Size(420, 46),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                Font = new Font("Segoe UI", 10.5f, FontStyle.Bold)
            };
            btnInstall.FlatAppearance.BorderSize = 1;
            btnInstall.Click += async (s, e) => await RunInstallAsync();

            progressBar = new ProgressBar
            {
                Location = new Point(24, 368),
                Size = new Size(420, 6),
                Style = ProgressBarStyle.Marquee,
                Visible = false
            };

            lblStatus = new Label
            {
                Location = new Point(24, 380),
                Size = new Size(420, 26),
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
                try { Process.Start(new ProcessStartInfo(ApiServer) { UseShellExecute = true }); } catch { }
            };

            lblFooter = new Label
            {
                Location = new Point(194, 412),
                Size = new Size(250, 32),
                Font = new Font("Segoe UI", 8f, FontStyle.Regular),
                TextAlign = ContentAlignment.MiddleRight,
                Text = "Dion Creative · AGPL-3.0"
            };

            Controls.Add(picWordmark);
            Controls.Add(btnTheme);
            Controls.Add(btnLang);
            Controls.Add(lblTitle);
            Controls.Add(lblSubtitle);
            Controls.Add(cardInfo);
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
                Shown += async (s, e) => await RunInstallAsync();
            }
        }

        private void ApplyAppearance()
        {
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
            cardInfo.BackColor = surface;
            lblInfoHead.ForeColor = muted;
            lblInfoPath.ForeColor = text;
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
            cardInfo.Invalidate();
        }

        private void ApplyLanguage()
        {
            var align = isArabic ? ContentAlignment.MiddleRight : ContentAlignment.MiddleLeft;
            lblTitle.TextAlign = align;
            lblSubtitle.TextAlign = align;
            lblInfoHead.TextAlign = align;

            if (isArabic)
            {
                btnLang.Text = "EN";
                lblTitle.Text = "دايون ريموت";
                lblSubtitle.Text = "نسخة أصلية بهوية دايون";
                lblInfoHead.Text = "مسار التنصيب · remote.dion.sy";
                btnQuick.Text = "دعم سريع";
                btnInstall.Text = "تنصيب دائم";
                btnPortal.Text = "بوابة الويب";
                if (!isBusy) lblStatus.Text = "جاهز للتشغيل المباشر";
            }
            else
            {
                btnLang.Text = "ع";
                lblTitle.Text = "Dion Remote";
                lblSubtitle.Text = "Native Dion Creative build";
                lblInfoHead.Text = "Install path · remote.dion.sy";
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
            lblStatus.ForeColor = isError
                ? (isDark ? Color.FromArgb(255, 164, 173) : Color.FromArgb(174, 53, 67))
                : (isDark ? Color.FromArgb(113, 223, 171) : Color.FromArgb(17, 99, 68));
        }

        private async Task RunPortableAsync()
        {
            if (isBusy) return;
            SetBusy(true, isArabic ? "جارٍ تجهيز الدعم..." : "Preparing quick support...");
            try
            {
                var exePath = await Task.Run(() =>
                {
                    var dir = GetPortableDir();
                    StopExistingProcesses(dir);
                    ExtractBundle(dir);
                    return Path.Combine(dir, AppExeName);
                });
                Process.Start(new ProcessStartInfo(exePath)
                {
                    WorkingDirectory = Path.GetDirectoryName(exePath),
                    UseShellExecute = true
                });
                SetBusy(false, isArabic ? "تم فتح دايون ريموت" : "Dion Remote launched");
            }
            catch (Exception ex)
            {
                SetBusy(false, (isArabic ? "فشل التشغيل: " : "Launch failed: ") + ex.Message, true);
            }
        }

        private async Task RunInstallAsync()
        {
            if (isBusy) return;
            if (!IsAdmin())
            {
                try
                {
                    Process.Start(new ProcessStartInfo(Application.ExecutablePath, "--install-now")
                    {
                        Verb = "runas",
                        UseShellExecute = true
                    });
                    Close();
                }
                catch
                {
                    SetBusy(false, isArabic ? "أُلغي تصريح المسؤول" : "Admin prompt cancelled", true);
                }
                return;
            }

            SetBusy(true, isArabic ? "جارٍ التنصيب في DionOne..." : "Installing to DionOne...");
            try
            {
                var exePath = await Task.Run(() => InstallNativeToProgramFiles());
                Process.Start(new ProcessStartInfo(exePath)
                {
                    WorkingDirectory = Path.GetDirectoryName(exePath),
                    UseShellExecute = true
                });
                SetBusy(false, isArabic ? "اكتمل التنصيب بنجاح" : "Installation completed");
            }
            catch (Exception ex)
            {
                SetBusy(false, (isArabic ? "فشل التنصيب: " : "Install failed: ") + ex.Message, true);
            }
        }
    }
}
