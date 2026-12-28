using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;

internal static class Launcher {
    internal const string Version = "1.0.0";
    internal const string XexHash = "c5a34f15e444b3e5bb9858e463623c004d246fa3ae1585c0fbc536774d6cb5c3";
    internal static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;

    internal static bool IsSupportedXexHash(string hash) {
        return String.Equals(hash, XexHash, StringComparison.OrdinalIgnoreCase);
    }
    internal static bool IsHeadless() {
        return !Environment.UserInteractive || !String.IsNullOrEmpty(Environment.GetEnvironmentVariable("CI")) || !String.IsNullOrEmpty(Environment.GetEnvironmentVariable("GITHUB_ACTIONS"));
    }
    internal static string ResolvedVersion {
        get {
            try {
                string path = Path.Combine(Root, "maintenance", "release.json");
                if (!File.Exists(path)) path = Path.Combine(Root, "release.json");
                if (File.Exists(path)) {
                    var obj = new System.Web.Script.Serialization.JavaScriptSerializer().DeserializeObject(File.ReadAllText(path)) as Dictionary<string, object>;
                    object v;
                    if (obj != null && obj.TryGetValue("version", out v)) {
                        string vs = v as string;
                        if (vs != null && UpdateService.VersionNumber(vs) >= 0) return vs;
                    }
                }
            } catch {}
            return Version;
        }
    }
    internal static string Game { get { return Path.Combine(Root, "game-data"); } }

    internal static string FindPackageIso(string root) {
        string folder = Path.Combine(root, "game");
        if (!Directory.Exists(folder) || (File.GetAttributes(folder) & FileAttributes.ReparsePoint) != 0) return null;
        string[] files = Directory.GetFiles(folder);
        Array.Sort(files, StringComparer.OrdinalIgnoreCase);
        int candidates = 0;
        foreach (string file in files) {
            if (!Path.GetExtension(file).Equals(".iso", StringComparison.OrdinalIgnoreCase)) continue;
            if (++candidates > 32) return null;
            if ((File.GetAttributes(file) & FileAttributes.ReparsePoint) != 0) continue;
            string hash;
            try { using (var disc = new Disc(file)) hash = disc.ExecutableHash(); }
            catch (Exception e) { if (!(e is IOException || e is InvalidDataException || e is UnauthorizedAccessException)) throw; continue; }
            if (IsSupportedXexHash(hash)) return file;
        }
        return null;
    }

    internal static DialogResult PickGame(OpenFileDialog picker) {
        using (var owner = new Form { TopMost = true, ShowInTaskbar = false, Opacity = 0, Width = 1, Height = 1, StartPosition = FormStartPosition.CenterScreen }) {
            owner.Show(); owner.Activate(); return picker.ShowDialog(owner);
        }
    }

    internal static string Hash(string path) {
        using (var f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1024 * 1024, FileOptions.SequentialScan))
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
    }

    internal static string InstalledXexHash(string directory) {
        string xex = Path.Combine(directory, "default.xex");
        if (!File.Exists(xex))
            throw new InvalidDataException("This build requires the original USA/Europe Xbox 360 release of Dynasty Warriors: Gundam 3 (Title ID 4E4D0834). default.xex was not found.");
        string hash = Hash(xex);
        if (!IsSupportedXexHash(hash))
            throw new InvalidDataException("This build requires the original USA/Europe Xbox 360 release of Dynasty Warriors: Gundam 3 (Title ID 4E4D0834). The selected default.xex does not match.");
        return hash;
    }

    internal static void Validate(string directory) {
        ValidateAndGetXexHash(directory);
    }

    internal static string ValidateAndGetXexHash(string directory) {
        string hash = InstalledXexHash(directory);
        if (!Directory.Exists(Path.Combine(directory, "Data")) || !Directory.Exists(Path.Combine(directory, "Res")))
            throw new InvalidDataException("The game Data and Res folders must be present beside default.xex.");
        string[] archives = { "LINKDATA.ANS", "LINKDATA.BNS", "LINKDATA.CNS" };
        long[] lengths = { 1247979520L, 921909248L, 1552631808L };
        for (int i = 0; i < archives.Length; i++) {
            var archive = new FileInfo(Path.Combine(directory, "Data", archives[i]));
            if (!archive.Exists || archive.Length != lengths[i])
                throw new InvalidDataException("The game archive is missing or incomplete: " + archives[i]);
        }
        return hash;
    }

    internal static string Quote(string value) {
        var b = new StringBuilder("\""); int slashes = 0;
        foreach (char c in value) {
            if (c == '\\') { slashes++; continue; }
            if (c == '"') b.Append('\\', slashes * 2 + 1).Append(c);
            else b.Append('\\', slashes).Append(c);
            slashes = 0;
        }
        return b.Append('\\', slashes * 2).Append('"').ToString();
    }

    internal static int Scale() {
        PlayerSettings.Ensure(Root);
        return PlayerSettings.Integer(Root, "graphics", "resolution_scale", 1, 1, 3);
    }

    internal static string Arguments() {
        return Arguments(Game);
    }

    internal static string Arguments(string gameDataDir) {
        string id = DateTime.UtcNow.ToString("yyyyMMdd-HHmmss") + "-" + Process.GetCurrentProcess().Id;
        int preference = Scale(), n = preference == 15 ? 1 : preference;
        int width = preference == 15 ? 1920 : 1280 * n, height = preference == 15 ? 1080 : 720 * n;
        string logLevel = PlayerSettings.GetString(Root, "logging", "level", "info");
        var doc = PlayerSettings.Load(Root);
        return "--game_data_root=" + Quote(gameDataDir) + " --user_data_root=" + Quote(Path.Combine(Root, "user-data"))
            + " --cache_root=" + Quote(Path.Combine(Root, "cache"))
            + " --log_file=" + Quote(Path.Combine(Root, "logs", "dwg3-" + id + ".log"))
            + " --log_level=" + logLevel + " --gpu_plugin=xenos --input_backend=sdl --mnk_mode=true"
            + " --user_language=" + PlayerSettings.Language(doc)
            + " --fullscreen=" + (PlayerSettings.Integer(Root, "video", "fullscreen", 0, 0, 1) != 0 ? "true" : "false")
            + " --dwg2_host_vsync=false --dwg3_skip_startup_logos=true"
            + " --resolution_scale=" + n + " --draw_resolution_scale_x=" + n + " --draw_resolution_scale_y=" + n
            + " --window_width=" + width + " --window_height=" + height;
    }

    internal static void CopyFolder(string source, string target, Action<string> report, CancellationToken token, SetupProgress progress = null) {
        long expected = MeasureFolder(source, token), copied = 0;
        CopyFolderTree(source, target, report, token, delegate(long count) {
            copied += count;
            if (progress != null) progress.Report(expected == 0 ? 0 : 0.95 * copied / expected, "Importing your game...");
        });
    }
    static long MeasureFolder(string source, CancellationToken token) {
        token.ThrowIfCancellationRequested();
        if ((File.GetAttributes(source) & FileAttributes.ReparsePoint) != 0) throw new IOException("Linked folders are not accepted during import.");
        long size = 0;
        foreach (string file in Directory.GetFiles(source)) {
            if ((File.GetAttributes(file) & FileAttributes.ReparsePoint) != 0) throw new IOException("Linked files are not accepted.");
            size = checked(size + new FileInfo(file).Length);
        }
        foreach (string dir in Directory.GetDirectories(source))
            if (!Path.GetFileName(dir).Equals("$SystemUpdate", StringComparison.OrdinalIgnoreCase)) size = checked(size + MeasureFolder(dir, token));
        return size;
    }
    static void CopyFolderTree(string source, string target, Action<string> report, CancellationToken token, Action<long> copied) {
        if ((File.GetAttributes(source) & FileAttributes.ReparsePoint) != 0) throw new IOException("Linked folders are not accepted during import.");
        Directory.CreateDirectory(target);
        foreach (string file in Directory.GetFiles(source)) {
            token.ThrowIfCancellationRequested();
            if ((File.GetAttributes(file) & FileAttributes.ReparsePoint) != 0) throw new IOException("Linked files are not accepted.");
            report("Importing your game...");
            using (var input = File.OpenRead(file))
            using (var output = new FileStream(Path.Combine(target, Path.GetFileName(file)), FileMode.CreateNew))
                Copy(input, output, input.Length, token, copied);
        }
        foreach (string dir in Directory.GetDirectories(source)) {
            if (Path.GetFileName(dir).Equals("$SystemUpdate", StringComparison.OrdinalIgnoreCase)) continue;
            CopyFolderTree(dir, Path.Combine(target, Path.GetFileName(dir)), report, token, copied);
        }
    }
    internal static void Copy(Stream input, Stream output, long bytes, CancellationToken token, Action<long> copied = null, byte[] buffer = null) {
        if (buffer == null) buffer = new byte[4 * 1024 * 1024];
        while (bytes > 0) {
            token.ThrowIfCancellationRequested();
            int count = input.Read(buffer, 0, (int)Math.Min(bytes, buffer.Length));
            if (count == 0) throw new EndOfStreamException("The game image is truncated.");
            output.Write(buffer, 0, count); bytes -= count;
            if (copied != null) copied(count);
        }
    }

    static void VerifySource(string source) {
        string hash;
        if (Path.GetExtension(source).Equals(".iso", StringComparison.OrdinalIgnoreCase)) {
            using (var disc = new Disc(source)) hash = disc.ExecutableHash();
        } else {
            if (!Path.GetFileName(source).Equals("default.xex", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Choose an ISO or default.xex with its original game folders.");
            hash = InstalledXexHash(Path.GetDirectoryName(source));
        }
        if (!IsSupportedXexHash(hash))
            throw new InvalidDataException("This build requires the original USA/Europe Xbox 360 release of Dynasty Warriors: Gundam 3 (Title ID 4E4D0834).");
    }

    internal static void Import(string source, Action<string> report, CancellationToken token, SetupProgress progress = null) {
        VerifySource(source);
        if (Directory.Exists(Game)) throw new IOException("game-data already exists. Your existing installation has been preserved.");
        string staging = Path.Combine(Root, "game-data.import-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(staging);
        try {
            if (Path.GetExtension(source).Equals(".iso", StringComparison.OrdinalIgnoreCase)) {
                using (var disc = new Disc(source)) disc.Extract(staging, report, token, progress);
            } else {
                string from = Path.GetFullPath(Path.GetDirectoryName(source)).TrimEnd('\\') + "\\";
                if (Path.GetFullPath(staging).StartsWith(from, StringComparison.OrdinalIgnoreCase))
                    throw new IOException("Choose the original extracted game folder outside this launcher folder.");
                Validate(from);
                CopyFolder(from, staging, report, token, progress);
            }
            if (progress != null) progress.Report(0.96, "Checking imported game files...");
            Validate(staging);
            token.ThrowIfCancellationRequested();
            Directory.Move(staging, Game);
            if (progress != null) progress.Report(1, "Game import complete.");
        } finally { if (Directory.Exists(staging)) Directory.Delete(staging, true); }
    }

    static void WriteInstalledMarker(string xexHash) {
        string[] lines = { ResolvedVersion, xexHash };
        string markerPath = Path.Combine(Root, "installed.txt");
        if (File.Exists(markerPath)) {
            string[] existing = File.ReadAllLines(markerPath);
            if (existing.Length == lines.Length && existing[0] == lines[0] && existing[1] == lines[1]) return;
        }
        File.WriteAllLines(markerPath, lines);
    }

    internal static void EnsureExecutable(Action<string> report, SetupProgress progress = null) {
        EnsureExecutable(Game, report, progress);
    }
    internal static void EnsureExecutable(string gameDataDir, Action<string> report, SetupProgress progress = null, string knownXexHash = null, bool skipReadyCheck = false) {
        string xexHash = knownXexHash ?? InstalledXexHash(gameDataDir);
        if (!skipReadyCheck && !PortableBuild.Ready(gameDataDir, xexHash)) PortableBuild.Prepare(gameDataDir, report, progress);
        string bin = Path.Combine(Root, "bin");
        if (!File.Exists(Path.Combine(bin, "dwg3.exe"))) throw new FileNotFoundException("Missing runtime file: dwg3.exe");
        foreach (string file in PortableBuild.RuntimeTargets())
            if (!File.Exists(Path.Combine(bin, file))) throw new FileNotFoundException("Missing runtime file: " + file);
        WriteInstalledMarker(xexHash);
    }

    static void RunSetup(Action<SetupProgress, CancellationToken> work, bool cancellable, bool interactive) {
        if (interactive) Progress.Run(work, cancellable);
        else work(new SetupProgress(delegate{}), CancellationToken.None);
    }

    static void ConfigureLaunchInfo(ProcessStartInfo info) {
        info.FileName = Path.Combine(Root, "bin", "dwg3.exe");
        info.WorkingDirectory = Path.Combine(Root, "bin");
        info.EnvironmentVariables["DWG2_GAME_DATA_ROOT"] = Game;
        info.Arguments = Arguments(Game);
    }

    internal static void PrepareLaunchTarget(ProcessStartInfo info) {
        PlayerSettings.Ensure(Root);
        if (!Directory.Exists(Game)) {
            string candidateIso = FindPackageIso(Root);
            if (candidateIso == null) throw new InvalidDataException("No installed game data was found in game-data.");
            RunSetup(delegate(SetupProgress progress, CancellationToken token) {
                Import(candidateIso, progress.ReportText, token, progress.Range(0, 0.25));
                token.ThrowIfCancellationRequested();
                progress.DisableCancellation();
                progress.Report(0.25, "Checking your installation...");
                string xexHash = ValidateAndGetXexHash(Game);
                EnsureExecutable(Game, progress.ReportText, progress.Range(0.25, 0.99), xexHash);
                progress.Report(0.99, "Finishing setup...");
            }, true, !IsHeadless());
        } else {
            string xexHash = ValidateAndGetXexHash(Game);
            if (!PortableBuild.Ready(Game, xexHash)) {
                RunSetup(delegate(SetupProgress progress, CancellationToken token) {
                    progress.Report(0.25, "Checking your installation...");
                    PortableBuild.Prepare(Game, progress.ReportText, progress.Range(0.25, 0.99));
                    EnsureExecutable(Game, progress.ReportText, null, xexHash, true);
                    progress.Report(0.99, "Finishing setup...");
                }, false, !IsHeadless());
            } else {
                EnsureExecutable(Game, delegate{}, null, xexHash, true);
            }
        }
        ConfigureLaunchInfo(info);
    }

    [STAThread] private static int Main(string[] args) {
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
        bool dry = false, validate = false, noLaunch = false, showVersion = false, showHelp = false;
        string import = null;
        try {
            for (int i = 0; i < args.Length; i++) {
                if (args[i] == "--dry-run") dry = true;
                else if (args[i] == "--validate") validate = true;
                else if (args[i] == "--no-launch") noLaunch = true;
                else if (args[i] == "--version") showVersion = true;
                else if (args[i] == "--help" || args[i] == "-h") showHelp = true;
                else if (args[i] == "--import" && i + 1 < args.Length) import = args[++i];
                else throw new ArgumentException("Unknown option: " + args[i]);
            }
            if (showVersion) { Console.WriteLine(ResolvedVersion); return 0; }
            if (showHelp) {
                Console.WriteLine("DWG3R " + ResolvedVersion + "\nUsage: DWG3R.exe [--version] [--help] [--dry-run] [--validate] [--no-launch] [--import <path>]");
                return 0;
            }
            if (dry) { File.WriteAllText(Path.Combine(Root, "launch-preview.txt"), Arguments()); return 0; }
            bool created;
            string mutexSuffix;
            using (var sha = SHA256.Create())
                mutexSuffix = BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(Path.GetFullPath(Root).ToLowerInvariant()))).Replace("-", "");
            using (var mutex = new Mutex(true, "Local\\DWG3-Launcher-" + mutexSuffix, out created)) {
                if (!created) throw new InvalidOperationException("The launcher or game is already running from this folder.");
                PlayerSettings.Ensure(Root);
                Directory.CreateDirectory(Path.Combine(Root, "logs"));
                if (validate) {
                    if (!Directory.Exists(Game)) throw new InvalidDataException("No installed game data was found in game-data.");
                    Validate(Game);
                    return 0;
                }
                bool headless = IsHeadless();
                bool anyInstalled = Directory.Exists(Game);
                bool needsImport = import != null || !anyInstalled;
                if (needsImport && import == null) {
                    import = FindPackageIso(Root);
                    if (import == null) {
                        if (headless) throw new InvalidDataException("No supported USA/Europe game image was found in the game folder. Pass --import <path> in headless mode.");
                        using (var picker = new OpenFileDialog()) {
                            picker.Title = "Import your Dynasty Warriors: Gundam 3 game";
                            picker.Filter = "Xbox 360 game image|*.iso;default.xex|ISO image|*.iso|Extracted game|default.xex";
                            if (PickGame(picker) != DialogResult.OK) return 0;
                            import = picker.FileName;
                        }
                    }
                }
                if (needsImport) {
                    bool firstInstall = !anyInstalled && !File.Exists(Path.Combine(Root, "installed.txt"));
                    VerifySource(import);
                    RunSetup(delegate(SetupProgress progress, CancellationToken token) {
                        Import(import, progress.ReportText, token, progress.Range(0, 0.25));
                        token.ThrowIfCancellationRequested();
                        progress.DisableCancellation();
                        progress.Report(0.25, "Checking your installation...");
                        string xexHash = ValidateAndGetXexHash(Game);
                        EnsureExecutable(Game, progress.ReportText, progress.Range(0.25, 0.99), xexHash);
                        progress.Report(0.99, "Finishing setup...");
                    }, true, !headless);
                    if (firstInstall) DesktopShortcut.TryEnsure(Root);
                } else {
                    string xexHash = ValidateAndGetXexHash(Game);
                    if (!PortableBuild.Ready(Game, xexHash)) {
                        RunSetup(delegate(SetupProgress progress, CancellationToken token) {
                            progress.Report(0.25, "Checking your installation...");
                            PortableBuild.Prepare(Game, progress.ReportText, progress.Range(0.25, 0.99));
                            EnsureExecutable(Game, progress.ReportText, null, xexHash, true);
                            progress.Report(0.99, "Finishing setup...");
                        }, false, !headless);
                    } else {
                        EnsureExecutable(Game, delegate{}, null, xexHash, true);
                    }
                }
                if (noLaunch) return 0;
                var info = new ProcessStartInfo {
                    UseShellExecute = false, WorkingDirectory = Path.Combine(Root, "bin"), CreateNoWindow = true,
                    RedirectStandardOutput = true, RedirectStandardError = true
                };
                ConfigureLaunchInfo(info);
                bool firstLaunch = true;
                using (var log = new StreamWriter(Path.Combine(Root, "logs", "last-console.log"), false, Encoding.UTF8))
                    GameSession.Run(info, log, null, delegate(ProcessStartInfo launchInfo) {
                        if (firstLaunch) { firstLaunch = false; return; }
                        PrepareLaunchTarget(launchInfo);
                    });
            }
            return 0;
        } catch (OperationCanceledException) { return 0; }
        catch (Exception e) {
            bool headless = IsHeadless();
            Console.Error.WriteLine(e.Message);
            try { File.WriteAllText(Path.Combine(Root, "launcher-error.txt"), e.ToString()); } catch {}
            if (!headless && !validate && !noLaunch && !dry && !showVersion && !showHelp && !(e is ArgumentException)) {
                using (var owner = new Form { TopMost = true, ShowInTaskbar = false, Opacity = 0, Width = 1, Height = 1 }) {
                    owner.Show(); owner.Activate();
                    MessageBox.Show(owner, e.Message, "DWG3 Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
            }
            return 1;
        }
    }
}

// Bounded read-only XDVDFS reader. Full-disc and game-partition Xbox 360 images.
internal sealed class Disc : IDisposable {
    readonly FileStream file; readonly BinaryReader reader; long partition;
    uint rootSector, rootLength; int files; long total, copied;
    readonly HashSet<long> directories = new HashSet<long>();
    internal Disc(string path) {
        file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 4 * 1024 * 1024, FileOptions.SequentialScan);
        reader = new BinaryReader(file);
        try {
            bool found = false;
            foreach (long offset in new long[] { 0, 0xFD90000, 0x2080000, 0x18300000 }) {
                if (offset + 0x10000 + 36 > file.Length) continue;
                file.Position = offset + 0x10000;
                if (Encoding.ASCII.GetString(reader.ReadBytes(20)) != "MICROSOFT*XBOX*MEDIA") continue;
                partition = offset; rootSector = reader.ReadUInt32(); rootLength = reader.ReadUInt32(); found = true; break;
            }
            if (!found) throw new InvalidDataException("No supported Xbox game filesystem was found in this ISO.");
        } catch { Dispose(); throw; }
    }
    byte[] Read(long offset, int count) {
        if (offset < 0 || count < 0 || offset > file.Length - count) throw new InvalidDataException("The ISO contains an out-of-range entry.");
        file.Position = offset; byte[] data = reader.ReadBytes(count); if (data.Length != count) throw new EndOfStreamException(); return data;
    }
    internal string ExecutableHash() {
        if (rootLength == 0 || rootLength > 16 * 1024 * 1024) return null;
        byte[] table = Read(partition + (long)rootSector * 2048, (int)rootLength);
        var pending = new Stack<int>(); var visited = new HashSet<int>(); pending.Push(0); string hash = null;
        while (pending.Count > 0) {
            int pos = pending.Pop(); if (!visited.Add(pos) || pos < 0 || pos + 14 > table.Length) throw new InvalidDataException("Invalid ISO root directory.");
            ushort left = BitConverter.ToUInt16(table, pos), right = BitConverter.ToUInt16(table, pos + 2);
            uint sector = BitConverter.ToUInt32(table, pos + 4), length = BitConverter.ToUInt32(table, pos + 8);
            int attr = table[pos + 12], count = table[pos + 13]; if (count == 0 || pos + 14 + count > table.Length) throw new InvalidDataException("Invalid ISO root name.");
            if (left != 0) pending.Push(left * 4); if (right != 0) pending.Push(right * 4);
            if ((attr & 0x10) != 0 || !Encoding.ASCII.GetString(table, pos + 14, count).Equals("default.xex", StringComparison.OrdinalIgnoreCase)) continue;
            if (hash != null || length == 0 || length > 64 * 1024 * 1024) return null;
            byte[] data = Read(partition + (long)sector * 2048, (int)length);
            using (var sha = SHA256.Create()) hash = BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant();
        }
        return hash;
    }
    internal void Extract(string destination, Action<string> report, CancellationToken token, SetupProgress progress = null) {
        if (progress != null) progress.Report(0, "Inspecting your game image...");
        DirectoryTree(rootSector, rootLength, destination, 0, report, token, false, 0, null, null);
        long expected = total; files = 0; total = 0; directories.Clear();
        byte[] copyBuffer = new byte[4 * 1024 * 1024];
        DirectoryTree(rootSector, rootLength, destination, 0, report, token, true, expected, progress, copyBuffer);
    }
    void DirectoryTree(uint sector, uint length, string destination, int depth, Action<string> report, CancellationToken token, bool extract, long expected, SetupProgress progress, byte[] copyBuffer) {
        if (length == 0) return;
        long offset = partition + (long)sector * 2048;
        if (depth > 32 || length > 16 * 1024 * 1024 || !directories.Add(offset)) throw new InvalidDataException("Invalid directory tree in ISO.");
        byte[] table = Read(offset, (int)length); var pending = new Stack<int>(); var visited = new HashSet<int>(); pending.Push(0);
        if (extract) Directory.CreateDirectory(destination);
        while (pending.Count > 0) {
            token.ThrowIfCancellationRequested(); int pos = pending.Pop();
            if (!visited.Add(pos) || pos < 0 || pos + 14 > table.Length) throw new InvalidDataException("Invalid directory node.");
            ushort left = BitConverter.ToUInt16(table, pos), right = BitConverter.ToUInt16(table, pos + 2);
            uint entrySector = BitConverter.ToUInt32(table, pos + 4), size = BitConverter.ToUInt32(table, pos + 8);
            int attr = table[pos + 12], nameLength = table[pos + 13];
            if (nameLength == 0 || pos + 14 + nameLength > table.Length) throw new InvalidDataException("Invalid ISO filename.");
            string name = Encoding.ASCII.GetString(table, pos + 14, nameLength);
            if (name == "." || name == ".." || name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 || name.EndsWith(".") || name.EndsWith(" ")) throw new InvalidDataException("Unsafe ISO filename.");
            string target = Path.Combine(destination, name);
            if (left != 0) pending.Push(left * 4); if (right != 0) pending.Push(right * 4);
            if (name.Equals("$SystemUpdate", StringComparison.OrdinalIgnoreCase)) continue;
            if ((attr & 0x10) != 0) DirectoryTree(entrySector, size, target, depth + 1, report, token, extract, expected, progress, copyBuffer);
            else {
                if (++files > 100000 || (total += size) > 32L * 1024 * 1024 * 1024) throw new InvalidDataException("Unreasonable ISO content size.");
                long start = partition + (long)entrySector * 2048;
                if (start > file.Length - size) throw new InvalidDataException("Truncated file in ISO.");
                if (extract) {
                    report("Importing your game..."); file.Position = start;
                    using (var output = new FileStream(target, FileMode.CreateNew, FileAccess.Write, FileShare.None, 4 * 1024 * 1024)) {
                        Launcher.Copy(file, output, size, token, delegate(long count) {
                            copied += count; if (progress != null) progress.Report(expected == 0 ? 0 : 0.95 * copied / expected, "Importing your game...");
                        }, copyBuffer);
                    }
                }
            }
        }
    }
    public void Dispose() { reader.Dispose(); file.Dispose(); }
}
