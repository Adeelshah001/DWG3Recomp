using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;

// One editable player file; unknown keys and comments survive edits.
internal static class PlayerSettings {
    internal static readonly string[] Profiles = { "controls.keyboard", "controls.playstation", "controls.xbox" };
    internal static readonly string[] Actions = { "a", "b", "x", "y", "lb", "rb", "lt", "rt", "back", "start", "l3", "r3", "up", "down", "left", "right", "left_stick_up", "left_stick_down", "left_stick_left", "left_stick_right", "right_stick_up", "right_stick_down", "right_stick_left", "right_stick_right", "fullscreen", "recomp_menu" };

    internal sealed class Ini {
        internal List<string> Lines = new List<string>();
        internal Dictionary<string, string> Values = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        internal Ini(string text) {
            if (text.Length > 1024 * 1024) throw new InvalidDataException("settings.ini is too large.");
            string section = "";
            foreach (string raw in text.TrimStart('\uFEFF').Replace("\r\n", "\n").Split('\n')) {
                Lines.Add(raw);
                string s = raw.Trim();
                if (s.Length == 0 || s[0] == ';' || s[0] == '#') continue;
                if (s[0] == '[' && s.EndsWith("]")) {
                    section = s.Substring(1, s.Length - 2).Trim();
                    if (section.Length == 0) throw new InvalidDataException("Empty settings section.");
                    continue;
                }
                int eq = s.IndexOf('=');
                if (eq <= 0 || section.Length == 0) throw new InvalidDataException("Invalid settings.ini line: " + raw);
                string key = section + "/" + s.Substring(0, eq).Trim(), value = s.Substring(eq + 1);
                int comment = value.IndexOfAny(new[] { ';', '#' });
                if (comment >= 0) value = value.Substring(0, comment);
                if (Values.ContainsKey(key)) throw new InvalidDataException("Duplicate settings.ini key: " + key);
                Values.Add(key, value.Trim());
            }
        }
        internal string Get(string section, string key, string fallback) {
            string v; return Values.TryGetValue(section + "/" + key, out v) ? v : fallback;
        }
        internal void Set(string section, string key, string value) {
            string current = ""; int insert = Lines.Count; bool found = false;
            for (int i = 0; i < Lines.Count; i++) {
                string s = Lines[i].Trim();
                if (s.StartsWith("[") && s.EndsWith("]")) {
                    if (found) { insert = i; break; }
                    current = s.Substring(1, s.Length - 2).Trim();
                    if (current.Equals(section, StringComparison.OrdinalIgnoreCase)) { found = true; insert = i + 1; }
                    continue;
                }
                if (current.Equals(section, StringComparison.OrdinalIgnoreCase)) {
                    insert = i + 1;
                    int eq = s.IndexOf('=');
                    if (eq > 0 && s.Substring(0, eq).Trim().Equals(key, StringComparison.OrdinalIgnoreCase)) {
                        int c = s.IndexOfAny(new[] { ';', '#' }, eq + 1);
                        Lines[i] = key + " = " + value + (c < 0 ? "" : " " + s.Substring(c));
                        Values[section + "/" + key] = value;
                        return;
                    }
                }
            }
            if (!found) { Lines.Add(""); Lines.Add("[" + section + "]"); insert = Lines.Count; }
            Lines.Insert(insert, key + " = " + value);
            Values[section + "/" + key] = value;
        }
        public override string ToString() { return String.Join("\n", Lines).TrimEnd('\n') + "\n"; }
    }

    internal static int Number(string text, int min, int max, string key) {
        int n; if (!Int32.TryParse(text, out n) || n < min || n > max) throw new InvalidDataException("Invalid " + key + " in settings.ini."); return n;
    }
    internal static Ini Load(string root) { return new Ini(File.ReadAllText(Path.Combine(root, "settings.ini"))); }
    internal static int Integer(string root, string section, string key, int fallback, int min, int max) {
        var doc = Load(root); return Number(doc.Get(section, key, fallback.ToString()), min, max, section + "/" + key);
    }
    internal static string GetString(string root, string section, string key, string fallback) {
        return Load(root).Get(section, key, fallback);
    }
    public static int Language(Ini doc) {
        int lang = Number(doc.Get("general", "language", "1"), 1, 6, "general/language");
        if (lang == 2) throw new InvalidDataException("Invalid general/language in settings.ini.");
        return lang;
    }

    internal static void Validate(Ini doc) {
        Language(doc);
        Number(doc.Get("graphics", "resolution_scale", "1"), 1, 3, "resolution_scale");
        int f = Number(doc.Get("camera", "fov_percent", "0"), 0, 100, "fov_percent");
        if (f % 5 != 0) throw new InvalidDataException("fov_percent must be a multiple of 5.");
        int fps = Number(doc.Get("video", "presentation_fps", "60"), 0, 120, "presentation_fps");
        if (fps != 0 && fps != 60 && fps != 120) throw new InvalidDataException("Invalid presentation_fps in settings.ini.");
        Number(doc.Get("video", "vsync", "0"), 0, 1, "vsync");
        Number(doc.Get("video", "fullscreen", "0"), 0, 1, "fullscreen");
        Number(doc.Get("video", "fps_counter", "0"), 0, 1, "fps_counter");
        for (int type = 0; type < 3; type++) {
            Number(doc.Get(Profiles[type], "deadzone", "0"), 0, 50, "deadzone");
            foreach (string action in Actions) foreach (string suffix in new[] { "", ".alternate" }) {
                string value = doc.Get(Profiles[type], action + suffix, "0,0,1,0");
                var v = value.Split(',').Select(x => Number(x, Int32.MinValue, Int32.MaxValue, action)).ToArray();
                if (v.Length != 4 || v[0] < 0 || v[0] > 3 || (v[0] != 0 && (v[3] < 0 || v[3] > 7 || (v[2] != 1 && v[2] != -1) ||
                    (type == 0 ? (v[0] != 1 || v[1] <= 0 || v[1] >= 256) : ((v[0] != 2 || v[1] < 0 || v[1] >= 26) && (v[0] != 3 || v[1] < 0 || v[1] >= 6) || v[3] != 0)))))
                    throw new InvalidDataException("Invalid control binding: " + Profiles[type] + "/" + action + suffix);
            }
        }
    }

    internal static void Ensure(string root) {
        string path = Path.Combine(root, "settings.ini");
        if (File.Exists(path)) {
            var existing = Load(root);
            if (existing.Get("graphics", "resolution_scale", "1") == "15") {
                existing.Set("graphics", "resolution_scale", "1");
                Validate(existing);
                string tempScale = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
                string backupScale = Path.Combine(root, "user-data", "settings-backup", DateTime.UtcNow.ToString("yyyyMMdd-HHmmss") + "-scale-" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(backupScale);
                File.WriteAllText(tempScale, existing.ToString(), new UTF8Encoding(false));
                try { File.Replace(tempScale, path, Path.Combine(backupScale, "settings.ini")); }
                finally { if (File.Exists(tempScale)) File.Delete(tempScale); }
            }
            Validate(existing);
            return;
        }
        Ini doc;
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("SettingsDefaults.ini")) {
            if (stream == null) throw new InvalidDataException("Default settings resource is missing.");
            using (var reader = new StreamReader(stream)) doc = new Ini(reader.ReadToEnd());
        }
        Validate(doc);
        string temp = path + "." + System.Diagnostics.Process.GetCurrentProcess().Id + ".tmp";
        File.WriteAllText(temp, doc.ToString(), new UTF8Encoding(false));
        try { File.Move(temp, path); } catch { if (File.Exists(temp)) File.Delete(temp); throw; }
    }
}
