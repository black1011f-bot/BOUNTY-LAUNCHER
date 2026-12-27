using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using CmlLib.Core;
using CmlLib.Core.Installers;

namespace BountyLauncher;

internal sealed class WindowsBuildProfile
{
    public string Id { get; set; } = Guid.NewGuid().ToString("N");
    public string Name { get; set; } = "Моя сборка";
    public string Version { get; set; } = "release";
    public string Loader { get; set; } = "Vanilla";
    public string Directory { get; set; } = "";
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;
    public DateTime? LastPlayed { get; set; }
}

internal sealed class WindowsBuildStore
{
    private readonly string _root;
    private readonly string _file;
    public string InstancesDirectory => Path.Combine(_root, "instances");

    public WindowsBuildStore(string root)
    {
        _root = root;
        _file = Path.Combine(root, "builds.json");
    }

    public List<WindowsBuildProfile> Load()
    {
        try
        {
            if (!File.Exists(_file)) return new List<WindowsBuildProfile>();
            var items = JsonSerializer.Deserialize<List<WindowsBuildProfile>>(File.ReadAllText(_file));
            return items?.Where(x => !string.IsNullOrWhiteSpace(x.Id) &&
                !string.IsNullOrWhiteSpace(x.Name) && !string.IsNullOrWhiteSpace(x.Version)).ToList()
                ?? new List<WindowsBuildProfile>();
        }
        catch { return new List<WindowsBuildProfile>(); }
    }

    public void Save(IReadOnlyCollection<WindowsBuildProfile> profiles)
    {
        Directory.CreateDirectory(_root);
        var temp = _file + ".tmp";
        File.WriteAllText(temp, JsonSerializer.Serialize(profiles, new JsonSerializerOptions { WriteIndented = true }));
        File.Move(temp, _file, true);
    }

    public WindowsBuildProfile Create(string name, string version)
    {
        var id = Guid.NewGuid().ToString("N");
        Directory.CreateDirectory(InstancesDirectory);
        var path = Path.Combine(InstancesDirectory, id);
        return new WindowsBuildProfile
        {
            Id = id,
            Name = name.Trim(),
            Version = version,
            Loader = "Vanilla",
            Directory = path,
            CreatedAt = DateTime.UtcNow
        };
    }

    public bool IsInstalled(WindowsBuildProfile profile)
    {
        var versionDirectory = Path.Combine(profile.Directory, "versions", profile.Version);
        return File.Exists(Path.Combine(versionDirectory, profile.Version + ".json")) &&
               File.Exists(Path.Combine(versionDirectory, profile.Version + ".jar"));
    }

    public bool Delete(WindowsBuildProfile profile)
    {
        var root = Path.GetFullPath(InstancesDirectory) + Path.DirectorySeparatorChar;
        var target = Path.GetFullPath(profile.Directory);
        if (!target.StartsWith(root, StringComparison.OrdinalIgnoreCase)) return false;
        if (Directory.Exists(target)) Directory.Delete(target, true);
        return true;
    }
}

internal sealed class WindowsBuildManagerWindow : Window
{
    private readonly WindowsBuildStore _store;
    private readonly Func<WindowsBuildProfile, Task> _launch;
    private readonly string _manifestDirectory;
    private readonly List<WindowsBuildProfile> _profiles;
    private readonly Dictionary<string, string> _versionTypes = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, DateTimeOffset> _versionDates = new(StringComparer.OrdinalIgnoreCase);
    private readonly ComboBox _category = new();
    private readonly TextBox _search = new();
    private readonly ComboBox _buildFilter = new();
    private readonly TextBox _buildSearch = new();
    private readonly ListBox _versions = new();
    private readonly ListBox _builds = new();
    private readonly TextBox _name = new();
    private readonly TextBlock _status = new();
    private readonly Button _create = new();
    private readonly Button _install = new();
    private readonly Button _run = new();
    private readonly Button _delete = new();
    private readonly Button _rename = new();
    private readonly Button _cancel = new();
    private readonly ProgressBar _progress = new() { Height = 7, Minimum = 0, Maximum = 100, Value = 0 };
    private CancellationTokenSource? _operationCts;
    private bool _busy;
    private readonly Grid _columnsGrid = new();
    private Border? _catalogCard;
    private Border? _buildCard;

    public WindowsBuildManagerWindow(string clientDirectory, string manifestDirectory,
        Func<WindowsBuildProfile, Task> launch)
    {
        _store = new WindowsBuildStore(clientDirectory);
        _manifestDirectory = manifestDirectory;
        _launch = launch;
        _profiles = _store.Load();

        Title = "Bounty Launcher — версии и сборки";
        Width = 1120;
        Height = 720;
        MinWidth = 680;
        MinHeight = 480;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        WindowsWindowSizing.FitToWorkArea(this, 1120, 720, 680, 480);
        SizeChanged += (_, _) => ApplyResponsiveLayout();
        Background = Brush("#090B0E");
        Foreground = Brushes.White;
        FontFamily = new FontFamily("Segoe UI");
        Content = BuildUi();
        Loaded += async (_, _) => await LoadCatalogAsync();
        _builds.SelectionChanged += (_, _) =>
        {
            if (SelectedBuild() is { } profile) _name.Text = profile.Name;
            UpdateButtons();
        };
        _versions.SelectionChanged += (_, _) => UpdateButtons();
        _category.SelectionChanged += (_, _) => FilterVersions();
        _search.TextChanged += (_, _) => FilterVersions();
        _buildFilter.SelectionChanged += (_, _) => RefreshBuilds(SelectedBuild()?.Id);
        _buildSearch.TextChanged += (_, _) => RefreshBuilds(SelectedBuild()?.Id);
    }

    private UIElement BuildUi()
    {
        var root = new Grid { Margin = new Thickness(22) };
        root.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        root.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
        root.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

        var heading = new StackPanel { Margin = new Thickness(0, 0, 0, 16) };
        heading.Children.Add(new TextBlock { Text = "МОИ СБОРКИ", FontSize = 23, FontWeight = FontWeights.Bold });
        heading.Children.Add(new TextBlock
        {
            Text = "Каталог Minecraft Java Edition, отдельные игровые папки и независимые профили.",
            Foreground = Brush("#9AA5B2"), FontSize = 11, Margin = new Thickness(0, 5, 0, 0)
        });
        root.Children.Add(heading);

        var columns = _columnsGrid;
        columns.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1.05, GridUnitType.Star) });
        columns.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(0.95, GridUnitType.Star) });
        var columnsScroll = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = columns
        };
        Grid.SetRow(columnsScroll, 1);
        root.Children.Add(columnsScroll);

        var catalog = Card();
        _catalogCard = catalog;
        var catalogStack = new StackPanel();
        catalogStack.Children.Add(SectionTitle("ОФИЦИАЛЬНЫЙ КАТАЛОГ"));
        var filterRow = new Grid { Margin = new Thickness(0, 10, 0, 8) };
        filterRow.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(130) });
        filterRow.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        _category.Items.Add("Все");
        _category.Items.Add("Release");
        _category.Items.Add("Snapshot");
        _category.Items.Add("Beta");
        _category.Items.Add("Alpha");
        _category.SelectedIndex = 0;
        StyleCombo(_category);
        _search.Height = 38;
        _search.Margin = new Thickness(8, 0, 0, 0);
        StyleTextBox(_search);
        filterRow.Children.Add(_category);
        Grid.SetColumn(_search, 1);
        filterRow.Children.Add(_search);
        catalogStack.Children.Add(filterRow);

        _versions.Background = Brush("#10151B");
        _versions.Foreground = Brushes.White;
        _versions.BorderThickness = new Thickness(0);
        _versions.FontSize = 12;
        _versions.Height = 240;
        catalogStack.Children.Add(_versions);
        catalog.Child = catalogStack;
        Grid.SetColumn(catalog, 0);
        columns.Children.Add(catalog);

        var buildCard = Card();
        _buildCard = buildCard;
        buildCard.Margin = new Thickness(12, 0, 0, 0);
        var buildStack = new StackPanel();
        buildStack.Children.Add(SectionTitle("ТВОИ УСТАНОВКИ"));

        var buildFilterRow = new Grid { Margin = new Thickness(0, 9, 0, 4) };
        buildFilterRow.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(138) });
        buildFilterRow.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        _buildFilter.Items.Add("Все");
        _buildFilter.Items.Add("Установленные");
        _buildFilter.Items.Add("Ожидают установки");
        _buildFilter.SelectedIndex = 0;
        StyleCombo(_buildFilter);
        _buildSearch.Height = 38;
        _buildSearch.Margin = new Thickness(7, 0, 0, 0);
        _buildSearch.ToolTip = "Поиск по названию, версии или загрузчику";
        StyleTextBox(_buildSearch);
        buildFilterRow.Children.Add(_buildFilter);
        Grid.SetColumn(_buildSearch, 1);
        buildFilterRow.Children.Add(_buildSearch);
        buildStack.Children.Add(buildFilterRow);

        _builds.Height = 220;
        _builds.Margin = new Thickness(0, 10, 0, 12);
        _builds.Background = Brush("#10151B");
        _builds.Foreground = Brushes.White;
        _builds.BorderThickness = new Thickness(0);
        buildStack.Children.Add(_builds);

        buildStack.Children.Add(SectionTitle("СОЗДАТЬ СБОРКУ"));
        _name.Text = "Моя сборка";
        _name.Margin = new Thickness(0, 8, 0, 9);
        StyleTextBox(_name);
        buildStack.Children.Add(_name);
        _create.Content = "СОЗДАТЬ ИЗ ВЫБРАННОЙ ВЕРСИИ";
        _create.Height = 40;
        _create.Click += (_, _) => CreateBuild();
        buildStack.Children.Add(_create);

        var buttons = new UniformGrid { Columns = 4, Margin = new Thickness(0, 14, 0, 0) };
        _install.Content = "УСТАНОВИТЬ";
        _run.Content = "ЗАПУСТИТЬ";
        _rename.Content = "ПЕРЕИМЕНОВАТЬ";
        _delete.Content = "УДАЛИТЬ";
        _install.Margin = new Thickness(0, 0, 4, 0);
        _run.Margin = new Thickness(3, 0, 3, 0);
        _rename.Margin = new Thickness(3, 0, 3, 0);
        _delete.Margin = new Thickness(4, 0, 0, 0);
        _install.Click += async (_, _) => await InstallSelectedAsync();
        _run.Click += async (_, _) => await RunSelectedAsync();
        _rename.Click += (_, _) => RenameSelected();
        _delete.Click += (_, _) => DeleteSelected();
        buttons.Children.Add(_install);
        buttons.Children.Add(_run);
        buttons.Children.Add(_rename);
        buttons.Children.Add(_delete);
        buildStack.Children.Add(buttons);
        buildCard.Child = buildStack;
        Grid.SetColumn(buildCard, 1);
        columns.Children.Add(buildCard);

        _status.Text = "Загружаем каталог Minecraft...";
        _status.Foreground = Brush("#AAB5C2");
        _status.FontSize = 10;
        _status.Margin = new Thickness(0, 8, 0, 0);
        _progress.Margin = new Thickness(0, 10, 0, 0);
        var footer = new StackPanel();
        footer.Children.Add(_progress);
        var statusRow = new DockPanel { Margin = new Thickness(0, 5, 0, 0) };
        _cancel.Content = "ОТМЕНИТЬ";
        _cancel.Width = 105;
        _cancel.Height = 30;
        _cancel.Margin = new Thickness(12, 0, 0, 0);
        _cancel.IsEnabled = false;
        _cancel.Click += (_, _) => _operationCts?.Cancel();
        DockPanel.SetDock(_cancel, Dock.Right);
        statusRow.Children.Add(_cancel);
        statusRow.Children.Add(_status);
        footer.Children.Add(statusRow);
        Grid.SetRow(footer, 2);
        root.Children.Add(footer);

        RefreshBuilds();
        UpdateButtons();
        ApplyResponsiveLayout();
        return root;
    }

    private async Task LoadCatalogAsync()
    {
        SetBusy(true);
        try
        {
            var launcher = new MinecraftLauncher(new MinecraftPath(_manifestDirectory));
            var versions = await launcher.GetAllVersionsAsync();
            _versionTypes.Clear();
            _versionDates.Clear();
            _versions.Items.Clear();
            foreach (var version in versions.OrderByDescending(x => x.ReleaseTime))
            {
                _versionTypes[version.Name] = version.Type?.ToString() ?? "release";
                _versionDates[version.Name] = version.ReleaseTime;
            }
            FilterVersions();
            _status.Text = $"Каталог загружен: {_versionTypes.Count} версий. Выбери тип и создай отдельную сборку.";
        }
        catch (Exception ex)
        {
            _status.Text = "Не удалось получить каталог Minecraft: " + ex.Message;
        }
        finally { SetBusy(false); }
    }

    private void FilterVersions()
    {
        if (_versionTypes.Count == 0) return;
        var category = _category.SelectedItem?.ToString() ?? "Все";
        var query = _search.Text.Trim();
        var previous = _versions.SelectedItem?.ToString();
        _versions.Items.Clear();
        foreach (var item in _versionTypes.OrderByDescending(x =>
            _versionDates.TryGetValue(x.Key, out var releaseDate) ? releaseDate : DateTimeOffset.MinValue))
        {
            var type = item.Value;
            var matchType = category == "Все" ||
                (category.Equals(type, StringComparison.OrdinalIgnoreCase)) ||
                (category == "Beta" && type.Contains("old_beta", StringComparison.OrdinalIgnoreCase)) ||
                (category == "Alpha" && type.Contains("old_alpha", StringComparison.OrdinalIgnoreCase));
            if (!matchType || (!string.IsNullOrWhiteSpace(query) &&
                !item.Key.Contains(query, StringComparison.OrdinalIgnoreCase))) continue;
            _versions.Items.Add(item.Key);
        }
        if (previous is not null && _versions.Items.Contains(previous)) _versions.SelectedItem = previous;
        else if (_versions.Items.Count > 0) _versions.SelectedIndex = 0;
        UpdateButtons();
    }

    private void CreateBuild()
    {
        var version = _versions.SelectedItem?.ToString();
        var name = _name.Text.Trim();
        if (string.IsNullOrWhiteSpace(version))
        {
            _status.Text = "Сначала выбери версию Minecraft.";
            return;
        }
        if (name.Length is < 2 or > 32)
        {
            _status.Text = "Название сборки должно содержать от 2 до 32 символов.";
            return;
        }
        var profile = _store.Create(name, version);
        _profiles.Insert(0, profile);
        _store.Save(_profiles);
        RefreshBuilds(profile.Id);
        _status.Text = $"Сборка «{profile.Name}» создана. Установка выполняется отдельно.";
    }

    private async Task InstallSelectedAsync()
    {
        var profile = SelectedBuild();
        if (profile is null) return;
        SetBusy(true);
        try
        {
            await InstallProfileAsync(profile);
            _status.Text = $"Minecraft {profile.Version} установлен в сборку «{profile.Name}».";
            RefreshBuilds(profile.Id);
        }
        catch (OperationCanceledException)
        {
            _status.Text = "Установка отменена. Сборка сохранена, можно продолжить позже.";
        }
        catch (Exception ex)
        {
            _status.Text = "Ошибка установки: " + ex.Message;
        }
        finally { SetBusy(false); }
    }

    private async Task InstallProfileAsync(WindowsBuildProfile profile)
    {
        var launcher = new MinecraftLauncher(new MinecraftPath(profile.Directory));
        _operationCts?.Dispose();
        _operationCts = new CancellationTokenSource();
        _cancel.IsEnabled = true;
        _progress.IsIndeterminate = false;
        _progress.Value = 0;
        EventHandler<InstallerProgressChangedEventArgs> progressHandler = (_, progress) =>
        {
            Dispatcher.Invoke(() =>
            {
                _status.Text = $"{progress.Name} ({progress.ProgressedTasks}/{progress.TotalTasks})";
                _progress.Value = progress.TotalTasks > 0
                    ? Math.Clamp(progress.ProgressedTasks * 100.0 / progress.TotalTasks, 0, 100)
                    : 0;
            });
        };
        launcher.FileProgressChanged += progressHandler;
        try
        {
            await launcher.InstallAsync(profile.Version, _operationCts.Token);
            _progress.Value = 100;
        }
        finally
        {
            launcher.FileProgressChanged -= progressHandler;
            _cancel.IsEnabled = false;
            _operationCts.Dispose();
            _operationCts = null;
        }
    }

    private async Task RunSelectedAsync()
    {
        var profile = SelectedBuild();
        if (profile is null) return;
        SetBusy(true);
        try
        {
            if (!_store.IsInstalled(profile))
            {
                _status.Text = $"Сначала устанавливаем Minecraft {profile.Version}...";
                await InstallProfileAsync(profile);
            }
            profile.LastPlayed = DateTime.UtcNow;
            _store.Save(_profiles);
            await _launch(profile);
            Close();
        }
        catch (OperationCanceledException)
        {
            _status.Text = "Установка отменена. Игра не запускалась.";
        }
        catch (Exception ex)
        {
            _status.Text = "Не удалось запустить сборку: " + ex.Message;
        }
        finally { SetBusy(false); if (IsLoaded) RefreshBuilds(profile.Id); }
    }

    private void RenameSelected()
    {
        var profile = SelectedBuild();
        if (profile is null) return;
        var name = _name.Text.Trim();
        if (name.Length is < 2 or > 32)
        {
            _status.Text = "Название сборки должно содержать от 2 до 32 символов.";
            return;
        }
        profile.Name = name;
        _store.Save(_profiles);
        RefreshBuilds(profile.Id);
        _status.Text = "Название сборки изменено.";
    }

    private void DeleteSelected()
    {
        var profile = SelectedBuild();
        if (profile is null) return;
        if (MessageBox.Show($"Удалить сборку «{profile.Name}» и её отдельные игровые файлы?",
            "Bounty Launcher — удалить сборку", MessageBoxButton.YesNo, MessageBoxImage.Warning) != MessageBoxResult.Yes)
            return;
        try
        {
            if (!_store.Delete(profile))
            {
                _status.Text = "Путь сборки находится вне папки клиента. Удаление отменено.";
                return;
            }
            _profiles.RemoveAll(x => x.Id == profile.Id);
            _store.Save(_profiles);
            RefreshBuilds();
            _status.Text = "Сборка и её игровые файлы удалены.";
        }
        catch (Exception ex) { _status.Text = "Не удалось удалить сборку: " + ex.Message; }
    }

    private WindowsBuildProfile? SelectedBuild()
    {
        if (_builds.SelectedItem is not ListBoxItem item || item.Tag is not string id) return null;
        return _profiles.FirstOrDefault(x => x.Id == id);
    }

    private void RefreshBuilds(string? selectedId = null)
    {
        _builds.Items.Clear();
        var statusFilter = _buildFilter.SelectedItem?.ToString() ?? "Все";
        var query = _buildSearch.Text.Trim();
        foreach (var profile in _profiles.OrderByDescending(x => x.LastPlayed ?? x.CreatedAt))
        {
            var installed = _store.IsInstalled(profile);
            if (statusFilter == "Установленные" && !installed) continue;
            if (statusFilter == "Ожидают установки" && installed) continue;
            if (!string.IsNullOrWhiteSpace(query) &&
                !profile.Name.Contains(query, StringComparison.OrdinalIgnoreCase) &&
                !profile.Version.Contains(query, StringComparison.OrdinalIgnoreCase) &&
                !profile.Loader.Contains(query, StringComparison.OrdinalIgnoreCase)) continue;

            var row = new StackPanel { Margin = new Thickness(7, 5, 7, 5) };
            row.Children.Add(new TextBlock { Text = profile.Name, FontSize = 13, FontWeight = FontWeights.Bold, Foreground = Brushes.White });
            row.Children.Add(new TextBlock
            {
                Text = $"Minecraft {profile.Version} • {profile.Loader} • {(installed ? "УСТАНОВЛЕНА" : "ТРЕБУЕТ УСТАНОВКИ")}",
                FontSize = 9, Foreground = Brush("#AAB5C2"), Margin = new Thickness(0, 3, 0, 0)
            });
            var item = new ListBoxItem { Content = row, Tag = profile.Id, Padding = new Thickness(2), Background = Brushes.Transparent };
            _builds.Items.Add(item);
            if (profile.Id == selectedId) _builds.SelectedItem = item;
        }
        if (_builds.SelectedIndex < 0 && _builds.Items.Count > 0) _builds.SelectedIndex = 0;
        UpdateButtons();
    }

    private void ApplyResponsiveLayout()
    {
        if (_catalogCard is null || _buildCard is null) return;
        var stacked = ActualWidth < 980;
        _columnsGrid.ColumnDefinitions.Clear();
        _columnsGrid.RowDefinitions.Clear();
        if (stacked)
        {
            _columnsGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            _columnsGrid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            _columnsGrid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            Grid.SetColumn(_catalogCard, 0);
            Grid.SetRow(_catalogCard, 0);
            Grid.SetColumn(_buildCard, 0);
            Grid.SetRow(_buildCard, 1);
            _catalogCard.Margin = new Thickness(0, 0, 0, 12);
            _buildCard.Margin = new Thickness(0);
            _versions.Height = 210;
            _builds.Height = 190;
        }
        else
        {
            _columnsGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1.05, GridUnitType.Star) });
            _columnsGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(0.95, GridUnitType.Star) });
            Grid.SetColumn(_catalogCard, 0);
            Grid.SetRow(_catalogCard, 0);
            Grid.SetColumn(_buildCard, 1);
            Grid.SetRow(_buildCard, 0);
            _catalogCard.Margin = new Thickness(0);
            _buildCard.Margin = new Thickness(12, 0, 0, 0);
            _versions.Height = 240;
            _builds.Height = 220;
        }
    }

    private void UpdateButtons()
    {
        var profile = SelectedBuild();
        _install.IsEnabled = !_busy && profile is not null && !_store.IsInstalled(profile);
        _run.IsEnabled = !_busy && profile is not null;
        _delete.IsEnabled = !_busy && profile is not null;
        _rename.IsEnabled = !_busy && profile is not null;
        _create.IsEnabled = !_busy && _versions.SelectedItem is not null;
        _cancel.IsEnabled = _operationCts is not null;
    }

    private void SetBusy(bool value)
    {
        _busy = value;
        _status.Text = value ? "Выполняется операция..." : _status.Text;
        UpdateButtons();
        _category.IsEnabled = !value;
        _search.IsEnabled = !value;
        _versions.IsEnabled = !value;
        _name.IsEnabled = !value;
        _buildFilter.IsEnabled = !value;
        _buildSearch.IsEnabled = !value;
        _progress.IsIndeterminate = value && _operationCts is null;
    }

    private static Border Card() => new()
    {
        Background = Brush("#14181E"),
        BorderBrush = Brush("#2C333D"),
        BorderThickness = new Thickness(1),
        CornerRadius = new CornerRadius(14),
        Padding = new Thickness(17)
    };

    private static TextBlock SectionTitle(string text) => new()
    {
        Text = text, Foreground = Brush("#AAB5C2"), FontSize = 10, FontWeight = FontWeights.Bold
    };

    private static SolidColorBrush Brush(string color) => new((Color)ColorConverter.ConvertFromString(color)!);

    private static void StyleCombo(ComboBox box)
    {
        box.Background = Brush("#202630");
        box.Foreground = Brushes.White;
        box.BorderBrush = Brush("#303946");
        box.Padding = new Thickness(8, 5, 8, 5);
        box.Height = 38;
    }

    private static void StyleTextBox(TextBox box)
    {
        box.Background = Brush("#202630");
        box.Foreground = Brushes.White;
        box.CaretBrush = Brushes.White;
        box.BorderBrush = Brush("#303946");
        box.Padding = new Thickness(10, 7, 10, 7);
        box.Height = 38;
    }
}
