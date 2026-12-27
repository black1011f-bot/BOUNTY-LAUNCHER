using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using System.Windows.Input;

namespace BountyLauncher;

internal sealed class BLMinecraftGraphicsOptions
{
    public string Preset { get; set; } = "auto";
    public int RenderDistance { get; set; } = 8;
    public int SimulationDistance { get; set; } = 6;
    public int FpsLimit { get; set; } = 60;
    public string GraphicsPreset { get; set; } = "fast";
    public string Clouds { get; set; } = "fast";
    public int Particles { get; set; } = 1;
    public bool SmoothLighting { get; set; } = true;
    public bool EntityShadows { get; set; }
    public int MipmapLevels { get; set; } = 2;
    public int EntityDistancePercent { get; set; } = 90;
    public int BiomeBlendRadius { get; set; } = 1;
    public bool Vsync { get; set; }

    public static BLMinecraftGraphicsOptions CreateProfile(string id)
    {
        return id switch
        {
            "performance" => new BLMinecraftGraphicsOptions
            {
                Preset = id, RenderDistance = 5, SimulationDistance = 5, FpsLimit = 60,
                GraphicsPreset = "fast", Clouds = "off", Particles = 2,
                SmoothLighting = false, EntityShadows = false, MipmapLevels = 0,
                EntityDistancePercent = 65, BiomeBlendRadius = 0, Vsync = false
            },
            "balanced" => new BLMinecraftGraphicsOptions
            {
                Preset = id, RenderDistance = 6, SimulationDistance = 5, FpsLimit = 60,
                GraphicsPreset = "fast", Clouds = "fast", Particles = 1,
                SmoothLighting = true, EntityShadows = false, MipmapLevels = 2,
                EntityDistancePercent = 90, BiomeBlendRadius = 1, Vsync = false
            },
            "quality" => new BLMinecraftGraphicsOptions
            {
                Preset = id, RenderDistance = 10, SimulationDistance = 7, FpsLimit = 90,
                GraphicsPreset = "fancy", Clouds = "fancy", Particles = 0,
                SmoothLighting = true, EntityShadows = true, MipmapLevels = 4,
                EntityDistancePercent = 125, BiomeBlendRadius = 3, Vsync = true
            },
            _ => CreateAutoProfile()
        };
    }

    private static BLMinecraftGraphicsOptions CreateAutoProfile()
    {
        var ramMb = GetPhysicalMemoryMb();
        if (ramMb < 4500)
            return new BLMinecraftGraphicsOptions
            {
                Preset = "auto", RenderDistance = 5, SimulationDistance = 5, FpsLimit = 45,
                GraphicsPreset = "fast", Clouds = "off", Particles = 2,
                SmoothLighting = false, EntityShadows = false, MipmapLevels = 0,
                EntityDistancePercent = 65, BiomeBlendRadius = 0, Vsync = false
            };
        if (ramMb < 7000)
        {
            var balanced = CreateProfile("balanced");
            balanced.Preset = "auto";
            return balanced;
        }
        return new BLMinecraftGraphicsOptions
        {
            Preset = "auto", RenderDistance = 8, SimulationDistance = 6, FpsLimit = 60,
            GraphicsPreset = "fast", Clouds = "fast", Particles = 1,
            SmoothLighting = true, EntityShadows = false, MipmapLevels = 3,
            EntityDistancePercent = 100, BiomeBlendRadius = 2, Vsync = false
        };
    }

    private static long GetPhysicalMemoryMb()
    {
        try
        {
            var status = new MEMORYSTATUSEX { Length = (uint)Marshal.SizeOf<MEMORYSTATUSEX>() };
            return GlobalMemoryStatusEx(ref status) ? (long)(status.TotalPhys / (1024 * 1024)) : 8192;
        }
        catch { return 8192; }
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
    private struct MEMORYSTATUSEX
    {
        public uint Length;
        public uint MemoryLoad;
        public ulong TotalPhys;
        public ulong AvailPhys;
        public ulong TotalPageFile;
        public ulong AvailPageFile;
        public ulong TotalVirtual;
        public ulong AvailVirtual;
        public ulong AvailExtendedVirtual;
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GlobalMemoryStatusEx(ref MEMORYSTATUSEX buffer);

    public static BLMinecraftGraphicsOptions Load(string path, string gameDirectory)
    {
        // Match Android's selected-instance behavior: the currently selected instance's
        // real options.txt wins over the shared preference snapshot.
        var installedOptions = ReadOptions(gameDirectory);
        if (installedOptions is not null) return installedOptions.Sanitize();

        try
        {
            if (File.Exists(path))
            {
                var saved = JsonSerializer.Deserialize<BLMinecraftGraphicsOptions>(File.ReadAllText(path));
                if (saved is not null) return saved.Sanitize();
            }
        }
        catch { }
        return CreateProfile("auto");
    }

    public BLMinecraftGraphicsOptions Sanitize()
    {
        RenderDistance = Math.Clamp(RenderDistance, 2, 32);
        SimulationDistance = Math.Clamp(SimulationDistance, 5, 32);
        FpsLimit = Math.Clamp(FpsLimit, 30, 260);
        GraphicsPreset = GraphicsPreset == "fancy" ? "fancy" : "fast";
        Clouds = Clouds is "off" or "fast" ? Clouds : "fancy";
        Particles = Math.Clamp(Particles, 0, 2);
        MipmapLevels = Math.Clamp(MipmapLevels, 0, 4);
        EntityDistancePercent = Math.Clamp(EntityDistancePercent, 50, 200);
        BiomeBlendRadius = Math.Clamp(BiomeBlendRadius, 0, 7);
        return this;
    }

    public void Save(string path)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllText(path, JsonSerializer.Serialize(Sanitize(), new JsonSerializerOptions { WriteIndented = true }));
    }

    public bool WriteToOptions(string gameDirectory)
    {
        try
        {
            var file = Path.Combine(gameDirectory, "options.txt");
            Directory.CreateDirectory(gameDirectory);
            var fast = GraphicsPreset == "fast";
            var cloudValue = Clouds switch { "off" => "false", "fast" => "fast", _ => "true" };
            var values = new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["maxFps"] = FpsLimit.ToString(CultureInfo.InvariantCulture),
                ["renderDistance"] = RenderDistance.ToString(CultureInfo.InvariantCulture),
                ["simulationDistance"] = SimulationDistance.ToString(CultureInfo.InvariantCulture),
                ["graphicsMode"] = fast ? "0" : "1",
                ["graphicsPreset"] = fast ? "fast" : "fancy",
                ["fancyGraphics"] = (!fast).ToString().ToLowerInvariant(),
                ["clouds"] = (Clouds != "off").ToString().ToLowerInvariant(),
                ["renderClouds"] = cloudValue,
                ["particles"] = Particles.ToString(CultureInfo.InvariantCulture),
                ["entityShadows"] = EntityShadows.ToString().ToLowerInvariant(),
                ["ao"] = SmoothLighting.ToString().ToLowerInvariant(),
                ["mipmapLevels"] = MipmapLevels.ToString(CultureInfo.InvariantCulture),
                ["entityDistanceScaling"] = (EntityDistancePercent / 100.0).ToString("0.00", CultureInfo.InvariantCulture),
                ["biomeBlendRadius"] = BiomeBlendRadius.ToString(CultureInfo.InvariantCulture),
                ["enableVsync"] = Vsync.ToString().ToLowerInvariant()
            };
            var existing = File.Exists(file) ? File.ReadAllLines(file, Encoding.UTF8) : Array.Empty<string>();
            var written = new HashSet<string>(StringComparer.Ordinal);
            var output = existing.Select(line =>
            {
                var colon = line.IndexOf(':');
                if (colon <= 0) return line;
                var key = line[..colon].Trim();
                if (!values.TryGetValue(key, out var value)) return line;
                written.Add(key);
                return key + ":" + value;
            }).ToList();
            foreach (var item in values)
                if (written.Add(item.Key)) output.Add(item.Key + ":" + item.Value);

            var temp = file + ".bounty.tmp";
            File.WriteAllText(temp, string.Join(Environment.NewLine, output) + Environment.NewLine, new UTF8Encoding(false));
            File.Move(temp, file, true);
            return new FileInfo(file).Length > 0;
        }
        catch { return false; }
    }

    public static BLMinecraftGraphicsOptions? ReadOptions(string gameDirectory)
    {
        try
        {
            var file = Path.Combine(gameDirectory, "options.txt");
            if (!File.Exists(file)) return null;
            var map = File.ReadLines(file).Select(line => line.IndexOf(':') is var i && i > 0
                    ? new KeyValuePair<string, string?>(line[..i], line[(i + 1)..].Trim().Trim('"'))
                    : new KeyValuePair<string, string?>(string.Empty, null))
                .Where(x => !string.IsNullOrEmpty(x.Key))
                .ToDictionary(x => x.Key, x => x.Value ?? string.Empty, StringComparer.Ordinal);
            var old = CreateProfile("auto");
            int Int(string key, int fallback) => map.TryGetValue(key, out var v) && int.TryParse(v, out var n) ? n : fallback;
            bool Bool(string key, bool fallback) => map.TryGetValue(key, out var v) && bool.TryParse(v, out var b) ? b : fallback;
            var fancy = map.GetValueOrDefault("graphicsPreset") == "fancy" ||
                        map.GetValueOrDefault("graphicsMode") == "1" ||
                        Bool("fancyGraphics", false);
            var clouds = map.GetValueOrDefault("renderClouds") ?? map.GetValueOrDefault("clouds");
            var cloudMode = clouds is "false" or "off" ? "off" : clouds == "fast" ? "fast" : "fancy";
            var scale = double.TryParse(map.GetValueOrDefault("entityDistanceScaling"), CultureInfo.InvariantCulture, out var sc) ? sc : old.EntityDistancePercent / 100.0;
            return new BLMinecraftGraphicsOptions
            {
                Preset = "custom",
                RenderDistance = Math.Clamp(Int("renderDistance", old.RenderDistance), 2, 32),
                SimulationDistance = Math.Clamp(Int("simulationDistance", old.SimulationDistance), 5, 32),
                FpsLimit = Math.Clamp(Int("maxFps", old.FpsLimit), 30, 260),
                GraphicsPreset = fancy ? "fancy" : "fast",
                Clouds = cloudMode,
                Particles = Math.Clamp(Int("particles", old.Particles), 0, 2),
                SmoothLighting = Bool("ao", old.SmoothLighting),
                EntityShadows = Bool("entityShadows", old.EntityShadows),
                MipmapLevels = Math.Clamp(Int("mipmapLevels", old.MipmapLevels), 0, 4),
                EntityDistancePercent = Math.Clamp((int)Math.Round(scale * 100), 50, 200),
                BiomeBlendRadius = Math.Clamp(Int("biomeBlendRadius", old.BiomeBlendRadius), 0, 7),
                Vsync = Bool("enableVsync", old.Vsync)
            };
        }
        catch { return null; }
    }
}

internal sealed record BLMinecraftKeyBinding(string Id, string Label, string DefaultValue);

internal static class BLMinecraftKeyBindings
{
    public static readonly IReadOnlyList<BLMinecraftKeyBinding> All = new[]
    {
        new BLMinecraftKeyBinding("key_key.forward", "Движение вперёд", "key.keyboard.w"),
        new BLMinecraftKeyBinding("key_key.left", "Движение влево", "key.keyboard.a"),
        new BLMinecraftKeyBinding("key_key.back", "Движение назад", "key.keyboard.s"),
        new BLMinecraftKeyBinding("key_key.right", "Движение вправо", "key.keyboard.d"),
        new BLMinecraftKeyBinding("key_key.jump", "Прыжок", "key.keyboard.space"),
        new BLMinecraftKeyBinding("key_key.sneak", "Присесть", "key.keyboard.left.shift"),
        new BLMinecraftKeyBinding("key_key.sprint", "Бег", "key.keyboard.left.control"),
        new BLMinecraftKeyBinding("key_key.inventory", "Инвентарь", "key.keyboard.e"),
        new BLMinecraftKeyBinding("key_key.chat", "Чат", "key.keyboard.t"),
        new BLMinecraftKeyBinding("key_key.drop", "Выбросить предмет", "key.keyboard.q"),
        new BLMinecraftKeyBinding("key_key.pickItem", "Выбрать блок", "key.mouse.middle"),
        new BLMinecraftKeyBinding("key_key.attack", "Атака", "key.mouse.left"),
        new BLMinecraftKeyBinding("key_key.use", "Использовать предмет", "key.mouse.right"),
        new BLMinecraftKeyBinding("key_key.playerlist", "Список игроков", "key.keyboard.tab"),
        new BLMinecraftKeyBinding("key_key.swapOffhand", "Сменить руку", "key.keyboard.f")
    };

    public static Dictionary<string, string> Read(string gameDirectory)
    {
        var result = All.ToDictionary(x => x.Id, x => x.DefaultValue, StringComparer.Ordinal);
        try
        {
            var path = Path.Combine(gameDirectory, "options.txt");
            if (!File.Exists(path)) return result;
            foreach (var line in File.ReadLines(path))
            {
                var split = line.IndexOf(':');
                if (split <= 0) continue;
                var key = line[..split];
                if (result.ContainsKey(key)) result[key] = line[(split + 1)..].Trim().Trim('"');
            }
        }
        catch { }
        return result;
    }

    public static bool Write(string gameDirectory, IDictionary<string, string> bindings)
    {
        try
        {
            Directory.CreateDirectory(gameDirectory);
            var path = Path.Combine(gameDirectory, "options.txt");
            var lines = File.Exists(path) ? File.ReadAllLines(path, Encoding.UTF8).ToList() : new List<string>();
            var keys = new HashSet<string>(StringComparer.Ordinal);
            var output = new List<string>();
            foreach (var line in lines)
            {
                var split = line.IndexOf(':');
                if (split <= 0) { output.Add(line); continue; }
                var key = line[..split];
                if (!bindings.TryGetValue(key, out var value)) { output.Add(line); continue; }
                if (keys.Add(key)) output.Add(key + ":" + value);
            }
            foreach (var pair in bindings)
                if (keys.Add(pair.Key)) output.Add(pair.Key + ":" + pair.Value);
            var temp = path + ".bounty-keys.tmp";
            File.WriteAllText(temp, string.Join(Environment.NewLine, output) + Environment.NewLine, new UTF8Encoding(false));
            File.Move(temp, path, true);
            return true;
        }
        catch { return false; }
    }

    public static string KeyToMinecraft(Key key)
    {
        var name = key switch
        {
            Key.LeftShift => "left.shift",
            Key.RightShift => "right.shift",
            Key.LeftCtrl => "left.control",
            Key.RightCtrl => "right.control",
            Key.LeftAlt => "left.alt",
            Key.RightAlt => "right.alt",
            Key.Return => "enter",
            Key.Escape => "escape",
            Key.Back => "backspace",
            Key.Delete => "delete",
            Key.Insert => "insert",
            Key.PageUp => "page.up",
            Key.PageDown => "page.down",
            Key.Left => "left",
            Key.Right => "right",
            Key.Up => "up",
            Key.Down => "down",
            Key.Space => "space",
            Key.Tab => "tab",
            Key.CapsLock => "caps.lock",
            Key.OemPlus => "equal",
            Key.OemMinus => "minus",
            Key.OemComma => "comma",
            Key.OemPeriod => "period",
            Key.OemQuestion => "slash",
            Key.OemSemicolon => "semicolon",
            Key.OemQuotes => "apostrophe",
            Key.OemOpenBrackets => "left.bracket",
            Key.OemCloseBrackets => "right.bracket",
            Key.OemPipe => "backslash",
            Key.D0 => "0", Key.D1 => "1", Key.D2 => "2", Key.D3 => "3", Key.D4 => "4",
            Key.D5 => "5", Key.D6 => "6", Key.D7 => "7", Key.D8 => "8", Key.D9 => "9",
            _ when (int)key >= (int)Key.A && (int)key <= (int)Key.Z => key.ToString().ToLowerInvariant(),
            _ when (int)key >= (int)Key.F1 && (int)key <= (int)Key.F24 => key.ToString().ToLowerInvariant(),
            _ => ""
        };
        return string.IsNullOrEmpty(name) ? "" : "key.keyboard." + name;
    }

    public static string FriendlyName(string binding)
    {
        var name = binding.Replace("key.keyboard.", "", StringComparison.Ordinal)
                          .Replace("key.mouse.", "MOUSE ", StringComparison.Ordinal)
                          .Replace('.', ' ')
                          .Replace('_', ' ')
                          .ToUpperInvariant();
        return name;
    }
}
