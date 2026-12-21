$ErrorActionPreference = 'Stop'

function Write-Utf8([string]$Path, [string]$Content) {
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Content, $encoding)
}

function Replace-Literal([string]$Path, [string]$Old, [string]$New, [string]$Label) {
    $content = [System.IO.File]::ReadAllText($Path)
    if ($content.Contains($New)) { return }
    if (-not $content.Contains($Old)) {
        throw "Expected source marker not found while applying $Label in $Path."
    }
    $content = $content.Replace($Old, $New)
    Write-Utf8 $Path $content
}

function Replace-First([string]$Content, [string]$Old, [string]$New, [string]$Label) {
    $index = $Content.IndexOf($Old, [System.StringComparison]::Ordinal)
    if ($index -lt 0) { throw "Expected UI marker not found: $Label" }
    return $Content.Substring(0, $index) + $New + $Content.Substring($index + $Old.Length)
}

$root = (Get-Location).Path
$programInfo = Join-Path $root 'program_info'
if (-not (Test-Path (Join-Path $root 'CMakeLists.txt'))) {
    throw 'Run this script from the Prism Launcher source root.'
}

Replace-Literal (Join-Path $root 'CMakeLists.txt') 'set(Launcher_APP_BINARY_NAME "prismlauncher" CACHE STRING "Name of the Launcher binary")' 'set(Launcher_APP_BINARY_NAME "bountylauncher" CACHE STRING "Name of the Launcher binary")' 'executable branding'
Replace-Literal (Join-Path $root 'launcher/main.cpp') 'Q_INIT_RESOURCE(prismlauncher);' 'Q_INIT_RESOURCE(bountylauncher);' 'Qt resource initializer'

$programCmake = Join-Path $programInfo 'CMakeLists.txt'
$replacements = @(
    @{ Old = 'set(Launcher_CommonName "PrismLauncher")'; New = 'set(Launcher_CommonName "BountyLauncher")'; Label = 'application name' },
    @{ Old = 'set(Launcher_DisplayName "Prism Launcher")'; New = 'set(Launcher_DisplayName "BOUNTY LAUNCHER")'; Label = 'display name' },
    @{ Old = 'set(Launcher_AppID "org.prismlauncher.PrismLauncher")'; New = 'set(Launcher_AppID "com.bountygaming.BountyLauncher")'; Label = 'application id' },
    @{ Old = 'set(Launcher_Domain "prismlauncher.org")'; New = 'set(Launcher_Domain "github.com/black1011f-bot/BOUNTY-LAUNCHER")'; Label = 'application domain' },
    @{ Old = 'set(Launcher_Git "https://github.com/PrismLauncher/PrismLauncher")'; New = 'set(Launcher_Git "https://github.com/black1011f-bot/BOUNTY-LAUNCHER")'; Label = 'project link' },
    @{ Old = 'set(Launcher_ENVName "PRISMLAUNCHER" PARENT_SCOPE)'; New = 'set(Launcher_ENVName "BOUNTYLAUNCHER" PARENT_SCOPE)'; Label = 'environment name' },
    @{ Old = 'set(Launcher_Authors "MultiMC & Prism Launcher Contributors")'; New = 'set(Launcher_Authors "Bounty Gaming, Prism Launcher and MultiMC Contributors")'; Label = 'credits' }
)
foreach ($entry in $replacements) {
    Replace-Literal $programCmake $entry.Old $entry.New $entry.Label
}

$sourceAppId = 'org.prismlauncher.PrismLauncher'
$targetAppId = 'com.bountygaming.BountyLauncher'
$copyMap = @(
    @{ Source = "$sourceAppId.desktop.in"; Target = "$targetAppId.desktop.in" },
    @{ Source = "$sourceAppId.metainfo.xml.in"; Target = "$targetAppId.metainfo.xml.in" },
    @{ Source = "$sourceAppId.mime.xml"; Target = "$targetAppId.mime.xml" },
    @{ Source = 'prismlauncher.rc.in'; Target = 'bountylauncher.rc.in' },
    @{ Source = 'prismlauncher.qrc.in'; Target = 'bountylauncher.qrc.in' },
    @{ Source = 'prismlauncher.manifest.in'; Target = 'bountylauncher.manifest.in' }
)
foreach ($pair in $copyMap) {
    $source = Join-Path $programInfo $pair.Source
    $target = Join-Path $programInfo $pair.Target
    if (-not (Test-Path $source)) { throw "Required upstream branding template is missing: $source" }
    if (-not (Test-Path $target)) { Copy-Item $source $target }
}

$logo = Join-Path $PSScriptRoot 'bounty-logo.svg'
if (-not (Test-Path $logo)) { throw "Missing BOUNTY logo: $logo" }
Copy-Item $logo (Join-Path $programInfo "$targetAppId.svg") -Force

foreach ($name in @("$targetAppId.desktop.in", "$targetAppId.metainfo.xml.in", "$targetAppId.mime.xml")) {
    $path = Join-Path $programInfo $name
    $content = [System.IO.File]::ReadAllText($path)
    $content = $content.Replace('Prism Launcher', 'BOUNTY LAUNCHER')
    $content = $content.Replace('PrismLauncher', 'BountyLauncher')
    $content = $content.Replace($sourceAppId, $targetAppId)
    Write-Utf8 $path $content
}

$mainWindowPath = Join-Path $root 'launcher/ui/MainWindow.cpp'
$mainWindow = [System.IO.File]::ReadAllText($mainWindowPath)
if (-not $mainWindow.Contains('// BOUNTY_STYLE_BEGIN')) {
$qss = @'
/* BOUNTY LAUNCHER — modified 2026-12-21 */
QWidget { color: #F2F2F2; font-family: "Segoe UI"; font-size: 10pt; background-color: #111111; }
QMainWindow, QDialog { background-color: #0B0B0B; }
QLabel { color: #F2F2F2; background: transparent; }
QToolBar { background: #151515; border: 0; spacing: 8px; padding: 8px; }
QMenuBar { background: #151515; color: #F2F2F2; spacing: 6px; padding: 4px; }
QMenuBar::item { padding: 7px 10px; border-radius: 6px; background: transparent; }
QMenuBar::item:selected { background: #333333; }
QMenu { background: #1B1B1B; color: #F2F2F2; border: 1px solid #444444; padding: 5px; }
QMenu::item { padding: 8px 18px; border-radius: 6px; }
QMenu::item:selected { background: #383838; color: #FFFFFF; }
QPushButton, QToolButton { background: #242424; color: #FFFFFF; border: 1px solid #444444; border-radius: 10px; padding: 8px 13px; }
QToolButton { padding: 7px; }
QPushButton:hover, QToolButton:hover { background: #343434; border-color: #777777; }
QPushButton:pressed, QToolButton:pressed { background: #F0F0F0; color: #101010; }
QPushButton:disabled, QToolButton:disabled { background: #191919; color: #777777; border-color: #2A2A2A; }
QPushButton:default { background: #EEEEEE; color: #101010; border-color: #EEEEEE; font-weight: 600; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit, QTextEdit, QPlainTextEdit { background: #191919; color: #F5F5F5; border: 1px solid #444444; border-radius: 8px; padding: 7px 9px; selection-background-color: #EEEEEE; selection-color: #101010; }
QComboBox::drop-down { border: 0; width: 25px; }
QComboBox QAbstractItemView { background: #1B1B1B; color: #FFFFFF; border: 1px solid #444444; selection-background-color: #3A3A3A; }
QListView, QTreeView, QTableView, QListWidget, QTreeWidget, QTableWidget { background: #121212; color: #F2F2F2; alternate-background-color: #1B1B1B; border: 1px solid #333333; border-radius: 8px; gridline-color: #333333; }
QAbstractItemView::item { padding: 6px; }
QAbstractItemView::item:selected { background: #363636; color: #FFFFFF; border-radius: 5px; }
QHeaderView::section { background: #202020; color: #F2F2F2; border: 0; border-bottom: 1px solid #444444; padding: 7px; }
QGroupBox { background: #141414; border: 1px solid #373737; border-radius: 10px; margin-top: 12px; padding: 8px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; color: #FFFFFF; }
QProgressBar { background: #1A1A1A; color: #FFFFFF; border: 1px solid #454545; border-radius: 8px; min-height: 16px; text-align: center; }
QProgressBar::chunk { background: #EDEDED; border-radius: 7px; }
QTabWidget::pane { border: 1px solid #393939; border-radius: 8px; }
QTabBar::tab { background: #191919; color: #D8D8D8; border: 1px solid #393939; padding: 8px 14px; border-top-left-radius: 8px; border-top-right-radius: 8px; }
QTabBar::tab:selected { background: #333333; color: #FFFFFF; }
QStatusBar { background: #151515; color: #D8D8D8; border-top: 1px solid #333333; }
QToolTip { background: #242424; color: #FFFFFF; border: 1px solid #666666; padding: 5px; border-radius: 5px; }
QScrollBar:vertical { background: #111111; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #555555; border-radius: 5px; min-height: 26px; }
QScrollBar::handle:vertical:hover { background: #777777; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: #111111; height: 12px; margin: 2px; }
QScrollBar::handle:horizontal { background: #555555; border-radius: 5px; min-width: 26px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
'@
    $prefix = @'
    ui->setupUi(this);

    // BOUNTY_STYLE_BEGIN — custom dark monochrome interface (2026-12-21).
    qApp->setStyleSheet(qApp->styleSheet() + QString::fromUtf8(R"BOUNTYQSS(
'@
    $suffix = @'
)BOUNTYQSS"));
    // BOUNTY_STYLE_END
'@
    $insertion = $prefix + $qss + $suffix
    if (-not $mainWindow.Contains('    ui->setupUi(this);')) { throw 'MainWindow setup anchor changed upstream.' }
    $mainWindow = $mainWindow.Replace('    ui->setupUi(this);', $insertion.TrimEnd())
    Write-Utf8 $mainWindowPath $mainWindow
}

$mainUiPath = Join-Path $root 'launcher/ui/MainWindow.ui'
$mainUi = [System.IO.File]::ReadAllText($mainUiPath)
$mainUi = Replace-First $mainUi '<width>800</width>' '<width>1280</width>' 'main window width'
$mainUi = Replace-First $mainUi '<height>600</height>' '<height>720</height>' 'main window height'
Write-Utf8 $mainUiPath $mainUi

$skinUiPath = Join-Path $root 'launcher/ui/dialogs/skins/SkinManageDialog.ui'
Replace-Literal $skinUiPath 'stretch="3,8"' 'stretch="5,8"' 'wider 3D skin preview'
Replace-Literal $skinUiPath 'stretch="2,1,3"' 'stretch="7,1,1"' 'taller 3D skin preview'

$progressHeader = Join-Path $root 'launcher/ui/dialogs/ProgressDialog.h'
Replace-Literal $progressHeader 'showSkipButton(const QString& label = tr("Abort"));' 'showSkipButton(const QString& label = tr("Cancel"));' 'clear download cancel label'


# Modern motion, remove upstream news/advertisement strip, and add Windows shortcuts.
$mainWindow = [System.IO.File]::ReadAllText($mainWindowPath)
if (-not $mainWindow.Contains('#include <QTimer>')) {
    $mainWindow = $mainWindow.Replace('#include <QToolButton>', '#include <QToolButton>' + [Environment]::NewLine + '#include <QTimer>' + [Environment]::NewLine + '#include <QtMath>')
}
if (-not $mainWindow.Contains('// BOUNTY_MOTION_BEGIN')) {
    $motion = @'
    // BOUNTY_MOTION_BEGIN — subtle animated monochrome backdrop.
    ui->newsToolBar->hide(); // Hide upstream news/announcement feed (including PineconeMC notices).
    auto* bountyBackdropTimer = new QTimer(this);
    connect(bountyBackdropTimer, &QTimer::timeout, this, [this, phase = 0]() mutable {
        phase = (phase + 1) % 360;
        const int shade = 17 + qRound((qSin(qDegreesToRadians(static_cast<double>(phase))) + 1.0) * 5.0);
        const int accent = shade + 5;
        ui->centralWidget->setStyleSheet(
            QStringLiteral("QWidget#centralWidget { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #%1%1%1, stop:0.52 #%2%2%2, stop:1 #0B0B0B); border-radius: 16px; }")
                .arg(shade, 2, 16, QLatin1Char('0')).arg(accent, 2, 16, QLatin1Char('0')));
    });
    bountyBackdropTimer->start(90);
    // BOUNTY_MOTION_END
'@
    if (-not $mainWindow.Contains('    ui->setupUi(this);')) { throw 'MainWindow setup anchor changed before motion patch.' }
    $mainWindow = $mainWindow.Replace('    ui->setupUi(this);', '    ui->setupUi(this);' + [Environment]::NewLine + [Environment]::NewLine + $motion.TrimEnd())
    Write-Utf8 $mainWindowPath $mainWindow
}

$installerTemplate = Join-Path $programInfo 'win_install.nsi.in'
if (Test-Path $installerTemplate) {
    $installer = [System.IO.File]::ReadAllText($installerTemplate)
    if (-not $installer.Contains('BOUNTY_DESKTOP_SHORTCUT')) {
        $shortcut = @'
  ; BOUNTY_DESKTOP_SHORTCUT — create Start Menu and Desktop launch shortcuts.
  CreateDirectory "$SMPROGRAMS\BOUNTY LAUNCHER"
  CreateShortCut "$SMPROGRAMS\BOUNTY LAUNCHER\BOUNTY LAUNCHER.lnk" "$INSTDIR\@Launcher_APP_BINARY_NAME@.exe" "" "$INSTDIR\@Launcher_APP_BINARY_NAME@.exe" 0
  CreateShortCut "$DESKTOP\BOUNTY LAUNCHER.lnk" "$INSTDIR\@Launcher_APP_BINARY_NAME@.exe" "" "$INSTDIR\@Launcher_APP_BINARY_NAME@.exe" 0

'@
        $marker = '  ; Write the installation path into the registry'
        if (-not $installer.Contains($marker)) { throw 'Windows installer shortcut insertion point not found.' }
        $installer = $installer.Replace($marker, $shortcut + $marker)
        Write-Utf8 $installerTemplate $installer
    }
} else {
    throw "Windows installer template not found: $installerTemplate"
}


# BOUNTY MENU — bundled runtime integration.
# The built-in component is shipped with the launcher and synchronized into
# compatible Fabric instances automatically; users never copy JAR files manually.
$instanceCppPath = Join-Path $root 'launcher/minecraft/MinecraftInstance.cpp'
$instanceCpp = [System.IO.File]::ReadAllText($instanceCppPath)
if (-not $instanceCpp.Contains('// BOUNTY_MENU_LAUNCH_INTEGRATION_BEGIN')) {
    $includeAnchor = '#include <QActionGroup>'
    if (-not $instanceCpp.Contains($includeAnchor)) { throw 'MinecraftInstance.cpp include anchor not found.' }
    $instanceCpp = $instanceCpp.Replace(
        $includeAnchor,
        $includeAnchor + [Environment]::NewLine +
        '#include <QCoreApplication>' + [Environment]::NewLine +
        '#include <QFile>' + [Environment]::NewLine +
        '#include <QFileInfo>'
    )

    $launchAnchor = @'
    // Scan mods folders for mods
    {
        process->appendStep(makeShared<ScanModFolders>(pptr));
    }
'@
    $launchPatch = @'
    // BOUNTY_MENU_LAUNCH_INTEGRATION_BEGIN
    // The launcher carries these runtime files in its own installation directory.
    // They are enabled only for the matching Minecraft/Fabric profile.
    if (getPackProfile()->getComponentVersion("net.minecraft") == QStringLiteral("1.21.11") &&
        !getPackProfile()->getComponentVersion("net.fabricmc.fabric-loader").isEmpty()) {
        const QString bountyAppDir = QCoreApplication::applicationDirPath();
        const QString bountyMenuSource = QDir(bountyAppDir).filePath(QStringLiteral("bounty-menu-embedded.jar"));
        const QString bountyApiSource = QDir(bountyAppDir).filePath(QStringLiteral("fabric-api-embedded.jar"));
        const QString bountyModsPath = modsRoot();
        if (QFileInfo::exists(bountyMenuSource) && QFileInfo::exists(bountyApiSource) &&
            QDir().mkpath(bountyModsPath)) {
            const QString bountyMenuTarget = QDir(bountyModsPath).filePath(QStringLiteral("bounty-menu-builtin.jar"));
            QFile::remove(bountyMenuTarget);
            QFile::copy(bountyMenuSource, bountyMenuTarget);

            const QDir bountyModsDir(bountyModsPath);
            const QStringList existingFabricApi = bountyModsDir.entryList(
                QStringList{ QStringLiteral("fabric-api*.jar") }, QDir::Files);
            if (existingFabricApi.isEmpty()) {
                const QString bountyApiTarget = bountyModsDir.filePath(QStringLiteral("fabric-api-builtin.jar"));
                if (!QFileInfo::exists(bountyApiTarget)) {
                    QFile::copy(bountyApiSource, bountyApiTarget);
                }
            }
        }
    }
    // BOUNTY_MENU_LAUNCH_INTEGRATION_END

    // Scan mods folders for mods
    {
        process->appendStep(makeShared<ScanModFolders>(pptr));
    }
'@
    if (-not $instanceCpp.Contains($launchAnchor)) { throw 'Minecraft launch hook anchor not found in pinned Prism source.' }
    $instanceCpp = $instanceCpp.Replace($launchAnchor, $launchPatch)
    Write-Utf8 $instanceCppPath $instanceCpp
}

# Install bundled runtime files into both the regular and portable install trees.
$cmakePath = Join-Path $root 'CMakeLists.txt'
$cmake = [System.IO.File]::ReadAllText($cmakePath)
if (-not $cmake.Contains('BOUNTY_MENU_RUNTIME_INSTALL')) {
    $cmake += @'

# BOUNTY_MENU_RUNTIME_INSTALL — bundled runtime payload used by the launcher.
install(FILES
    "${CMAKE_SOURCE_DIR}/bounty-menu-embedded.jar"
    "${CMAKE_SOURCE_DIR}/fabric-api-embedded.jar"
    DESTINATION .
)
'@
    Write-Utf8 $cmakePath $cmake
}

# Include the same runtime payload in the NSIS installer.
$installerTemplate = Join-Path $programInfo 'win_install.nsi.in'
$installer = [System.IO.File]::ReadAllText($installerTemplate)
if (-not $installer.Contains('BOUNTY_MENU_EMBEDDED_INSTALL')) {
    $installerAnchor = '  File "@Launcher_APP_BINARY_NAME@_updater.exe"'
    if (-not $installer.Contains($installerAnchor)) { throw 'NSIS payload insertion point not found.' }
    $installer = $installer.Replace(
        $installerAnchor,
        $installerAnchor + [Environment]::NewLine +
        '  ; BOUNTY_MENU_EMBEDDED_INSTALL' + [Environment]::NewLine +
        '  File "bounty-menu-embedded.jar"' + [Environment]::NewLine +
        '  File "fabric-api-embedded.jar"'
    )
    $deleteAnchor = '  Delete $INSTDIR\@Launcher_APP_BINARY_NAME@_updater.exe'
    if ($installer.Contains($deleteAnchor)) {
        $installer = $installer.Replace(
            $deleteAnchor,
            $deleteAnchor + [Environment]::NewLine +
            '  Delete $INSTDIR\bounty-menu-embedded.jar' + [Environment]::NewLine +
            '  Delete $INSTDIR\fabric-api-embedded.jar'
        )
    }
    Write-Utf8 $installerTemplate $installer
}


# BOUNTY DASHBOARD REDESIGN — replace Prism's visible shell with the BOUNTY home experience.
# Existing instance model/actions remain the source of truth; these controls are real launcher actions.
$heroSource = Join-Path $PSScriptRoot 'bounty-night.jpg'
if (-not (Test-Path $heroSource)) { throw "Missing BOUNTY hero artwork: $heroSource" }
$heroDir = Join-Path $root 'launcher/resources/backgrounds'
New-Item -ItemType Directory -Force -Path $heroDir | Out-Null
Copy-Item $heroSource (Join-Path $heroDir 'bounty-night.jpg') -Force

$qrcPath = Join-Path $programInfo 'bountylauncher.qrc.in'
$qrc = [System.IO.File]::ReadAllText($qrcPath)
if (-not $qrc.Contains('bounty/hero.jpg')) {
    $qrc = $qrc.Replace('</qresource>', '        <file alias="bounty/hero.jpg">../launcher/resources/backgrounds/bounty-night.jpg</file>' + [Environment]::NewLine + '    </qresource>')
    Write-Utf8 $qrcPath $qrc
}

$mainHeaderPath = Join-Path $root 'launcher/ui/MainWindow.h'
$mainHeader = [System.IO.File]::ReadAllText($mainHeaderPath)
if (-not $mainHeader.Contains('// BOUNTY_DASHBOARD_MEMBERS')) {
    $mainHeader = $mainHeader.Replace('class QLabel;', 'class QLabel;' + [Environment]::NewLine + 'class QPushButton;')
    $memberAnchor = '    Task* m_versionLoadTask = nullptr;'
    $memberBlock = @'
    // BOUNTY_DASHBOARD_MEMBERS
    QLabel* m_bountySelectedName = nullptr;
    QLabel* m_bountySelectedStatus = nullptr;
    QLabel* m_bountySelectedIcon = nullptr;
    QPushButton* m_bountyLaunchButton = nullptr;
    QPushButton* m_bountyEditButton = nullptr;
    // BOUNTY_DASHBOARD_MEMBERS_END

    Task* m_versionLoadTask = nullptr;
'@
    if (-not $mainHeader.Contains($memberAnchor)) { throw 'MainWindow member insertion point not found.' }
    $mainHeader = $mainHeader.Replace($memberAnchor, $memberBlock.TrimEnd())
    Write-Utf8 $mainHeaderPath $mainHeader
}

$mainWindow = [System.IO.File]::ReadAllText($mainWindowPath)
if (-not $mainWindow.Contains('// BOUNTY_DASHBOARD_BEGIN')) {
    $includeAnchor = '#include <QHBoxLayout>'
    $mainWindow = $mainWindow.Replace(
        $includeAnchor,
        $includeAnchor + [Environment]::NewLine +
        '#include <QFrame>' + [Environment]::NewLine +
        '#include <QPixmap>' + [Environment]::NewLine +
        '#include <QPushButton>' + [Environment]::NewLine +
        '#include <QVBoxLayout>' + [Environment]::NewLine +
        '#include <QScrollBar>'
    )

    $dashboardPatch = @'
        // BOUNTY_DASHBOARD_BEGIN
        view->setObjectName(QStringLiteral("bountyInstancesView"));
        view->setMinimumHeight(260);
        view->viewport()->setStyleSheet(QStringLiteral("background: #111315; border: 0;"));

        auto* bountyRoot = new QWidget(ui->centralWidget);
        bountyRoot->setObjectName(QStringLiteral("bountyRoot"));
        auto* bountyRootLayout = new QHBoxLayout(bountyRoot);
        bountyRootLayout->setContentsMargins(0, 0, 0, 0);
        bountyRootLayout->setSpacing(0);

        auto* bountySidebar = new QFrame(bountyRoot);
        bountySidebar->setObjectName(QStringLiteral("bountySidebar"));
        bountySidebar->setFixedWidth(208);
        auto* bountySidebarLayout = new QVBoxLayout(bountySidebar);
        bountySidebarLayout->setContentsMargins(18, 24, 18, 18);
        bountySidebarLayout->setSpacing(8);

        auto* bountyBrandRow = new QHBoxLayout();
        auto* bountyLogo = new QLabel(bountySidebar);
        bountyLogo->setFixedSize(44, 44);
        bountyLogo->setAlignment(Qt::AlignCenter);
        bountyLogo->setPixmap(APPLICATION->logo().pixmap(QSize(44, 44)));
        bountyBrandRow->addWidget(bountyLogo);
        auto* bountyBrandText = new QVBoxLayout();
        auto* bountyBrand = new QLabel(QStringLiteral("BOUNTY"), bountySidebar);
        bountyBrand->setObjectName(QStringLiteral("bountyBrand"));
        auto* bountyBrandSub = new QLabel(QStringLiteral("LAUNCHER"), bountySidebar);
        bountyBrandSub->setObjectName(QStringLiteral("bountyBrandSub"));
        bountyBrandText->addWidget(bountyBrand);
        bountyBrandText->addWidget(bountyBrandSub);
        bountyBrandRow->addLayout(bountyBrandText);
        bountyBrandRow->addStretch(1);
        bountySidebarLayout->addLayout(bountyBrandRow);

        auto* bountyWorkspaceLabel = new QLabel(tr("РАБОЧЕЕ ПРОСТРАНСТВО"), bountySidebar);
        bountyWorkspaceLabel->setObjectName(QStringLiteral("bountySectionLabel"));
        bountyWorkspaceLabel->setContentsMargins(6, 24, 0, 4);
        bountySidebarLayout->addWidget(bountyWorkspaceLabel);

        auto makeBountyNav = [bountySidebar](const QString& mark, const QString& text) {
            auto* button = new QPushButton(QStringLiteral("%1   %2").arg(mark, text), bountySidebar);
            button->setObjectName(QStringLiteral("bountyNavButton"));
            button->setCheckable(true);
            button->setAutoExclusive(true);
            button->setMinimumHeight(44);
            button->setCursor(Qt::PointingHandCursor);
            button->setFocusPolicy(Qt::NoFocus);
            return button;
        };

        auto* bountyOverviewButton = makeBountyNav(QStringLiteral("⌂"), tr("Обзор"));
        auto* bountyBuildsButton = makeBountyNav(QStringLiteral("▦"), tr("Мои сборки"));
        auto* bountyModsButton = makeBountyNav(QStringLiteral("⬡"), tr("Модификации"));
        auto* bountySkinsButton = makeBountyNav(QStringLiteral("◇"), tr("Скины"));
        auto* bountySettingsButton = makeBountyNav(QStringLiteral("⚙"), tr("Настройки"));
        bountyOverviewButton->setChecked(true);
        bountySidebarLayout->addWidget(bountyOverviewButton);
        bountySidebarLayout->addWidget(bountyBuildsButton);
        bountySidebarLayout->addWidget(bountyModsButton);
        bountySidebarLayout->addWidget(bountySkinsButton);
        bountySidebarLayout->addWidget(bountySettingsButton);
        bountySidebarLayout->addStretch(1);

        auto* bountyAccountButton = new QPushButton(tr("УЧЁТНАЯ ЗАПИСЬ   ›"), bountySidebar);
        bountyAccountButton->setObjectName(QStringLiteral("bountyAccountButton"));
        bountyAccountButton->setMinimumHeight(42);
        bountyAccountButton->setCursor(Qt::PointingHandCursor);
        bountySidebarLayout->addWidget(bountyAccountButton);
        auto* bountySidebarFooter = new QLabel(QStringLiteral("BOUNTY GAMING   •   PC"), bountySidebar);
        bountySidebarFooter->setObjectName(QStringLiteral("bountySidebarFooter"));
        bountySidebarLayout->addWidget(bountySidebarFooter);

        auto* bountyContent = new QWidget(bountyRoot);
        bountyContent->setObjectName(QStringLiteral("bountyContent"));
        auto* bountyContentLayout = new QVBoxLayout(bountyContent);
        bountyContentLayout->setContentsMargins(26, 22, 26, 20);
        bountyContentLayout->setSpacing(16);

        auto* bountyHeader = new QHBoxLayout();
        auto* bountyHeaderText = new QVBoxLayout();
        auto* bountyEyebrow = new QLabel(QStringLiteral("BOUNTY GAMING  /  MINECRAFT"), bountyContent);
        bountyEyebrow->setObjectName(QStringLiteral("bountyEyebrow"));
        auto* bountyPageTitle = new QLabel(tr("Игровой центр"), bountyContent);
        bountyPageTitle->setObjectName(QStringLiteral("bountyPageTitle"));
        bountyHeaderText->addWidget(bountyEyebrow);
        bountyHeaderText->addWidget(bountyPageTitle);
        bountyHeader->addLayout(bountyHeaderText);
        bountyHeader->addStretch(1);

        auto* bountyMoreMenu = new QMenu(this);
        bountyMoreMenu->addAction(ui->actionCheckUpdate);
        bountyMoreMenu->addSeparator();
        bountyMoreMenu->addAction(ui->actionViewLauncherRootFolder);
        bountyMoreMenu->addAction(ui->actionViewLogsFolder);
        bountyMoreMenu->addSeparator();
        bountyMoreMenu->addActions(ui->helpMenu->actions());
        auto* bountyMoreButton = new QPushButton(tr("ЕЩЁ"), bountyContent);
        bountyMoreButton->setObjectName(QStringLiteral("bountyGhostButton"));
        bountyMoreButton->setMenu(bountyMoreMenu);
        bountyHeader->addWidget(bountyMoreButton);

        auto* bountyNewButton = new QPushButton(tr("+  СОЗДАТЬ СБОРКУ"), bountyContent);
        bountyNewButton->setObjectName(QStringLiteral("bountySecondaryButton"));
        bountyHeader->addWidget(bountyNewButton);
        bountyContentLayout->addLayout(bountyHeader);

        auto* bountyHero = new QFrame(bountyContent);
        bountyHero->setObjectName(QStringLiteral("bountyHero"));
        bountyHero->setMinimumHeight(224);
        auto* bountyHeroLayout = new QHBoxLayout(bountyHero);
        bountyHeroLayout->setContentsMargins(26, 22, 14, 14);
        bountyHeroLayout->setSpacing(18);

        auto* bountyHeroCopy = new QVBoxLayout();
        bountyHeroCopy->setSpacing(8);
        auto* bountyHeroTag = new QLabel(tr("ТВОЯ ИГРА  •  ТВОИ ПРАВИЛА"), bountyHero);
        bountyHeroTag->setObjectName(QStringLiteral("bountyHeroTag"));
        auto* bountyHeroTitle = new QLabel(tr("Твой мир.\nТвои правила."), bountyHero);
        bountyHeroTitle->setObjectName(QStringLiteral("bountyHeroTitle"));
        bountyHeroTitle->setWordWrap(true);
        auto* bountyHeroDescription = new QLabel(
            tr("Запускай Minecraft, управляй сборками и настраивай игру в одном месте."),
            bountyHero);
        bountyHeroDescription->setObjectName(QStringLiteral("bountyHeroDescription"));
        bountyHeroDescription->setWordWrap(true);
        bountyHeroCopy->addWidget(bountyHeroTag);
        bountyHeroCopy->addWidget(bountyHeroTitle);
        bountyHeroCopy->addWidget(bountyHeroDescription);
        bountyHeroCopy->addStretch(1);

        auto* bountyHeroButtons = new QHBoxLayout();
        bountyHeroButtons->setSpacing(10);
        m_bountyLaunchButton = new QPushButton(tr("ЗАПУСТИТЬ СБОРКУ"), bountyHero);
        m_bountyLaunchButton->setObjectName(QStringLiteral("bountyPrimaryButton"));
        m_bountyLaunchButton->setMinimumHeight(44);
        m_bountyLaunchButton->setEnabled(false);
        auto* bountyHeroCreateButton = new QPushButton(tr("СОЗДАТЬ"), bountyHero);
        bountyHeroCreateButton->setObjectName(QStringLiteral("bountyHeroCreateButton"));
        bountyHeroCreateButton->setMinimumHeight(44);
        bountyHeroButtons->addWidget(m_bountyLaunchButton);
        bountyHeroButtons->addWidget(bountyHeroCreateButton);
        bountyHeroCopy->addLayout(bountyHeroButtons);
        bountyHeroLayout->addLayout(bountyHeroCopy, 1);

        auto* bountyHeroArt = new QLabel(bountyHero);
        bountyHeroArt->setObjectName(QStringLiteral("bountyHeroArt"));
        bountyHeroArt->setFixedSize(340, 194);
        bountyHeroArt->setAlignment(Qt::AlignCenter);
        const QPixmap bountyHeroPixmap(QStringLiteral(":/bounty/hero.jpg"));
        if (!bountyHeroPixmap.isNull()) {
            bountyHeroArt->setPixmap(bountyHeroPixmap.scaled(
                QSize(340, 194), Qt::KeepAspectRatioByExpanding, Qt::SmoothTransformation));
        } else {
            bountyHeroArt->setText(QStringLiteral("BOUNTY"));
        }
        bountyHeroLayout->addWidget(bountyHeroArt, 0, Qt::AlignVCenter);
        bountyContentLayout->addWidget(bountyHero);

        auto* bountyLibraryRow = new QHBoxLayout();
        bountyLibraryRow->setSpacing(14);

        auto* bountyLibraryCard = new QFrame(bountyContent);
        bountyLibraryCard->setObjectName(QStringLiteral("bountyCard"));
        auto* bountyLibraryLayout = new QVBoxLayout(bountyLibraryCard);
        bountyLibraryLayout->setContentsMargins(18, 15, 18, 14);
        bountyLibraryLayout->setSpacing(10);
        auto* bountyLibraryHeader = new QHBoxLayout();
        auto* bountyLibraryTitle = new QLabel(tr("Мои сборки"), bountyLibraryCard);
        bountyLibraryTitle->setObjectName(QStringLiteral("bountyCardTitle"));
        auto* bountyLibraryHint = new QLabel(tr("УСТАНОВЛЕННЫЕ ВЕРСИИ"), bountyLibraryCard);
        bountyLibraryHint->setObjectName(QStringLiteral("bountySectionLabel"));
        bountyLibraryHeader->addWidget(bountyLibraryTitle);
        bountyLibraryHeader->addStretch(1);
        bountyLibraryHeader->addWidget(bountyLibraryHint);
        bountyLibraryLayout->addLayout(bountyLibraryHeader);
        bountyLibraryLayout->addWidget(view, 1);
        bountyLibraryRow->addWidget(bountyLibraryCard, 1);

        auto* bountyDetailsCard = new QFrame(bountyContent);
        bountyDetailsCard->setObjectName(QStringLiteral("bountyDetailsCard"));
        bountyDetailsCard->setMinimumWidth(248);
        bountyDetailsCard->setMaximumWidth(286);
        auto* bountyDetailsLayout = new QVBoxLayout(bountyDetailsCard);
        bountyDetailsLayout->setContentsMargins(18, 18, 18, 18);
        bountyDetailsLayout->setSpacing(10);
        auto* bountyDetailsEyebrow = new QLabel(tr("ВЫБРАННАЯ СБОРКА"), bountyDetailsCard);
        bountyDetailsEyebrow->setObjectName(QStringLiteral("bountySectionLabel"));
        m_bountySelectedIcon = new QLabel(bountyDetailsCard);
        m_bountySelectedIcon->setObjectName(QStringLiteral("bountySelectedIcon"));
        m_bountySelectedIcon->setFixedSize(76, 76);
        m_bountySelectedIcon->setAlignment(Qt::AlignCenter);
        m_bountySelectedIcon->setPixmap(APPLICATION->logo().pixmap(QSize(64, 64)));
        m_bountySelectedName = new QLabel(tr("Выбери сборку"), bountyDetailsCard);
        m_bountySelectedName->setObjectName(QStringLiteral("bountySelectedName"));
        m_bountySelectedName->setWordWrap(true);
        m_bountySelectedStatus = new QLabel(tr("Нет выбранной сборки"), bountyDetailsCard);
        m_bountySelectedStatus->setObjectName(QStringLiteral("bountySelectedStatus"));
        auto* bountyDetailsDivider = new QFrame(bountyDetailsCard);
        bountyDetailsDivider->setFrameShape(QFrame::HLine);
        bountyDetailsDivider->setObjectName(QStringLiteral("bountyDetailsDivider"));
        m_bountyEditButton = new QPushButton(tr("НАСТРОИТЬ СБОРКУ"), bountyDetailsCard);
        m_bountyEditButton->setObjectName(QStringLiteral("bountySecondaryButton"));
        m_bountyEditButton->setMinimumHeight(40);
        m_bountyEditButton->setEnabled(false);
        auto* bountyFolderButton = new QPushButton(tr("ОТКРЫТЬ ПАПКУ"), bountyDetailsCard);
        bountyFolderButton->setObjectName(QStringLiteral("bountyGhostButton"));
        bountyFolderButton->setMinimumHeight(38);
        bountyDetailsLayout->addWidget(bountyDetailsEyebrow);
        bountyDetailsLayout->addSpacing(8);
        bountyDetailsLayout->addWidget(m_bountySelectedIcon, 0, Qt::AlignLeft);
        bountyDetailsLayout->addWidget(m_bountySelectedName);
        bountyDetailsLayout->addWidget(m_bountySelectedStatus);
        bountyDetailsLayout->addSpacing(4);
        bountyDetailsLayout->addWidget(bountyDetailsDivider);
        bountyDetailsLayout->addStretch(1);
        bountyDetailsLayout->addWidget(m_bountyEditButton);
        bountyDetailsLayout->addWidget(bountyFolderButton);
        bountyLibraryRow->addWidget(bountyDetailsCard, 0);
        bountyContentLayout->addLayout(bountyLibraryRow, 1);

        bountyRootLayout->addWidget(bountySidebar);
        bountyRootLayout->addWidget(bountyContent, 1);
        ui->horizontalLayout->addWidget(bountyRoot);

        connect(bountyOverviewButton, &QPushButton::clicked, this, [view] {
            view->verticalScrollBar()->setValue(0);
        });
        connect(bountyBuildsButton, &QPushButton::clicked, this, [view] {
            view->verticalScrollBar()->setValue(0);
        });
        connect(bountyModsButton, &QPushButton::clicked, this, [this] { ui->actionViewCentralModsFolder->trigger(); });
        connect(bountySkinsButton, &QPushButton::clicked, this, [this] { ui->actionManageSkins->trigger(); });
        connect(bountySettingsButton, &QPushButton::clicked, this, [this] { ui->actionSettings->trigger(); });
        connect(bountyNewButton, &QPushButton::clicked, this, [this] { ui->actionAddInstance->trigger(); });
        connect(bountyHeroCreateButton, &QPushButton::clicked, this, [this] { ui->actionAddInstance->trigger(); });
        connect(m_bountyLaunchButton, &QPushButton::clicked, this, [this] { ui->actionLaunchInstance->trigger(); });
        connect(m_bountyEditButton, &QPushButton::clicked, this, [this] { ui->actionEditInstance->trigger(); });
        connect(bountyFolderButton, &QPushButton::clicked, this, [this] { ui->actionViewSelectedInstFolder->trigger(); });
        connect(bountyAccountButton, &QPushButton::clicked, this, [this, bountyAccountButton] {
            if (auto* accountMenu = ui->actionAccountsButton->menu()) {
                accountMenu->exec(bountyAccountButton->mapToGlobal(QPoint(0, bountyAccountButton->height())));
            }
        });

        bountyRoot->setStyleSheet(R"BOUNTY_STYLE(
            QWidget#bountyRoot { background: #090A0C; color: #F4F4F4; }
            QWidget#bountyContent { background: #090A0C; }
            QFrame#bountySidebar { background: #101113; border-right: 1px solid #27292D; }
            QLabel#bountyBrand { color: #FFFFFF; font-size: 15pt; font-weight: 800; letter-spacing: 2px; }
            QLabel#bountyBrandSub { color: #85888E; font-size: 8pt; font-weight: 700; letter-spacing: 3px; }
            QLabel#bountySectionLabel, QLabel#bountyEyebrow, QLabel#bountyHeroTag { color: #96999F; font-size: 8pt; font-weight: 700; letter-spacing: 1px; }
            QLabel#bountySidebarFooter { color: #696C72; font-size: 8pt; padding-top: 12px; }
            QLabel#bountyPageTitle { color: #FFFFFF; font-size: 21pt; font-weight: 800; }
            QPushButton#bountyNavButton { text-align: left; background: transparent; color: #AEB1B7; border: 1px solid transparent; border-radius: 10px; padding: 9px 12px; font-size: 10pt; font-weight: 600; }
            QPushButton#bountyNavButton:hover { background: #1D1F22; color: #FFFFFF; }
            QPushButton#bountyNavButton:checked { background: #292C30; color: #FFFFFF; border: 1px solid #3B3E43; }
            QPushButton#bountyAccountButton { text-align: left; background: #1A1C1F; color: #E5E5E5; border: 1px solid #34373C; border-radius: 9px; padding: 8px 11px; }
            QFrame#bountyHero { background: #17191C; border: 1px solid #34373C; border-radius: 16px; }
            QLabel#bountyHeroTitle { color: #FFFFFF; font-size: 25pt; font-weight: 900; }
            QLabel#bountyHeroDescription { color: #CFD0D3; font-size: 10pt; }
            QLabel#bountyHeroArt { background: #1B1D20; border: 1px solid #44474C; border-radius: 12px; }
            QFrame#bountyCard, QFrame#bountyDetailsCard { background: #121416; border: 1px solid #303338; border-radius: 14px; }
            QLabel#bountyCardTitle { color: #FFFFFF; font-size: 14pt; font-weight: 800; }
            QLabel#bountySelectedIcon { background: #202226; border: 1px solid #41444A; border-radius: 12px; }
            QLabel#bountySelectedName { color: #FFFFFF; font-size: 14pt; font-weight: 800; }
            QLabel#bountySelectedStatus { color: #A5A8AE; font-size: 9pt; }
            QFrame#bountyDetailsDivider { background: #34373C; max-height: 1px; border: 0; }
            QPushButton#bountyPrimaryButton { background: #F1F1F1; color: #101113; border: 1px solid #FFFFFF; border-radius: 9px; padding: 10px 17px; font-weight: 800; letter-spacing: 1px; }
            QPushButton#bountyPrimaryButton:hover { background: #D7D7D7; }
            QPushButton#bountyPrimaryButton:disabled { background: #37393D; color: #85888E; border-color: #484B50; }
            QPushButton#bountySecondaryButton { background: #292C30; color: #FFFFFF; border: 1px solid #45484E; border-radius: 9px; padding: 9px 13px; font-weight: 700; }
            QPushButton#bountySecondaryButton:hover { background: #383B40; border-color: #70747B; }
            QPushButton#bountySecondaryButton:disabled { color: #71747A; background: #1B1D20; border-color: #303338; }
            QPushButton#bountyHeroCreateButton, QPushButton#bountyGhostButton { background: transparent; color: #D1D3D7; border: 1px solid #4A4D53; border-radius: 9px; padding: 9px 13px; font-weight: 700; }
            QPushButton#bountyHeroCreateButton:hover, QPushButton#bountyGhostButton:hover { background: #25282C; color: #FFFFFF; }
            QFrame#bountyCard QScrollBar:vertical { background: #121416; width: 10px; }
            QFrame#bountyCard QScrollBar::handle:vertical { background: #4B4F55; border-radius: 5px; }
        )BOUNTY_STYLE");

        // Hide the old Prism toolbar shell. Its actions stay wired to the new BOUNTY controls and menus.
        ui->menuBar->hide();
        ui->mainToolBar->hide();
        ui->instanceToolBar->hide();
        ui->newsToolBar->hide();
        ui->statusBar->hide();
        setMinimumSize(1080, 680);
        // BOUNTY_DASHBOARD_END
'@
    $viewAnchor = '        ui->horizontalLayout->addWidget(view);'
    if (-not $mainWindow.Contains($viewAnchor)) { throw 'Main instance view insertion point not found.' }
    $mainWindow = $mainWindow.Replace($viewAnchor, $dashboardPatch.TrimEnd())

    $mainWindow = $mainWindow.Replace(
        'void MainWindow::updateMainToolBar()' + [Environment]::NewLine + '{' + [Environment]::NewLine +
        '    ui->menuBar->setVisible(APPLICATION->settings()->get("MenuBarInsteadOfToolBar").toBool());' + [Environment]::NewLine +
        '    ui->mainToolBar->setVisible(ui->menuBar->isNativeMenuBar() || !APPLICATION->settings()->get("MenuBarInsteadOfToolBar").toBool());' + [Environment]::NewLine + '}',
        'void MainWindow::updateMainToolBar()' + [Environment]::NewLine + '{' + [Environment]::NewLine +
        '    // BOUNTY_DASHBOARD_TOOLBARS_HIDDEN' + [Environment]::NewLine +
        '    ui->menuBar->hide();' + [Environment]::NewLine +
        '    ui->mainToolBar->hide();' + [Environment]::NewLine +
        '    ui->instanceToolBar->hide();' + [Environment]::NewLine +
        '    ui->newsToolBar->hide();' + [Environment]::NewLine + '}'
    )

    $instanceAnchor = '        updateInstanceToolIcon(m_selectedInstance->iconKey());'
    $instanceUpdates = @'
        updateInstanceToolIcon(m_selectedInstance->iconKey());
        if (m_bountySelectedName) {
            m_bountySelectedName->setText(m_selectedInstance->name());
        }
        if (m_bountySelectedStatus) {
            m_bountySelectedStatus->setText(m_selectedInstance->isRunning() ? tr("ЗАПУЩЕНА") : tr("ГОТОВА К ЗАПУСКУ"));
        }
        if (m_bountySelectedIcon) {
            m_bountySelectedIcon->setPixmap(m_changeIconButton->icon().pixmap(QSize(64, 64)));
        }
        if (m_bountyLaunchButton) {
            m_bountyLaunchButton->setEnabled(ui->actionLaunchInstance->isEnabled());
        }
        if (m_bountyEditButton) {
            m_bountyEditButton->setEnabled(ui->actionEditInstance->isEnabled());
        }
'@
    if (-not $mainWindow.Contains('// BOUNTY_DASHBOARD_INSTANCE_STATE')) {
        if (-not $mainWindow.Contains($instanceAnchor)) { throw 'Instance state update anchor not found.' }
        $mainWindow = $mainWindow.Replace($instanceAnchor, $instanceUpdates.TrimEnd() + [Environment]::NewLine + '        // BOUNTY_DASHBOARD_INSTANCE_STATE')
    }

    $emptyAnchor = '    updateInstanceToolIcon("default");'
    $emptyUpdate = @'
    updateInstanceToolIcon("default");
    if (m_bountySelectedName) {
        m_bountySelectedName->setText(tr("Выбери сборку"));
    }
    if (m_bountySelectedStatus) {
        m_bountySelectedStatus->setText(tr("Нет выбранной сборки"));
    }
    if (m_bountySelectedIcon) {
        m_bountySelectedIcon->setPixmap(APPLICATION->logo().pixmap(QSize(64, 64)));
    }
    if (m_bountyLaunchButton) {
        m_bountyLaunchButton->setEnabled(false);
    }
    if (m_bountyEditButton) {
        m_bountyEditButton->setEnabled(false);
    }
'@
    if (-not $mainWindow.Contains('// BOUNTY_DASHBOARD_EMPTY_STATE')) {
        if (-not $mainWindow.Contains($emptyAnchor)) { throw 'Empty instance state anchor not found.' }
        $mainWindow = $mainWindow.Replace($emptyAnchor, $emptyUpdate.TrimEnd() + [Environment]::NewLine + '    // BOUNTY_DASHBOARD_EMPTY_STATE')
    }
    Write-Utf8 $mainWindowPath $mainWindow
}

# Keep the entire launcher in the BOUNTY black/white visual language, including dialogs.
$mainUiPath = Join-Path $root 'launcher/ui/MainWindow.ui'
if (-not (Test-Path $mainUiPath)) { throw "Missing main window UI: $mainUiPath" }

Write-Host 'BOUNTY custom BOUNTY dashboard, built-in menu integration, motion, shortcuts and branding patch applied successfully.'


# BOUNTY WINTER EXPERIENCE — snowfall, animated start, click sounds and complete cat removal.
$mainWindowPath = Join-Path $root 'launcher/ui/MainWindow.cpp'
$mainWindow = [System.IO.File]::ReadAllText($mainWindowPath)
if (-not $mainWindow.Contains('#include "BountyUIComponents.h"')) {
    $includeAnchor = '#include "ui_MainWindow.h"'
    if (-not $mainWindow.Contains($includeAnchor)) { throw 'MainWindow UI include anchor not found.' }
    $mainWindow = $mainWindow.Replace($includeAnchor, $includeAnchor + [Environment]::NewLine + '#include "BountyUIComponents.h"')
}

if (-not $mainWindow.Contains('// BOUNTY_WINTER_EXPERIENCE_BEGIN')) {
    $constructorAnchor = '    retranslateUi();' + [Environment]::NewLine + '}'
    $constructorPatch = @'
    retranslateUi();

    // BOUNTY_WINTER_EXPERIENCE_BEGIN
    // Remove every user-facing way to enable the old cat background.
    ui->actionCAT->setChecked(false);
    ui->actionCAT->setEnabled(false);
    ui->actionCAT->setVisible(false);
    ui->mainToolBar->removeAction(ui->actionCAT);
    ui->viewMenu->removeAction(ui->actionCAT);
    ui->actionViewCatPackFolder->setEnabled(false);
    ui->actionViewCatPackFolder->setVisible(false);
    ui->foldersMenu->removeAction(ui->actionViewCatPackFolder);
    if (m_catSeparator) m_catSeparator->setVisible(false);
    APPLICATION->settings()->set("EnableCat", false);
    APPLICATION->settings()->set("TheCat", false);
    if (view) view->setPaintCat(false);

    // Every clickable control gets a short pulse; menus and actions get a soft
    // system click sound. The filter suppresses duplicate beeps for buttons
    // that trigger an QAction behind the scenes.
    auto* bountyInteractionSounds = new BountyUI::InteractionFilter();
    bountyInteractionSounds->setParent(qApp);
    qApp->installEventFilter(bountyInteractionSounds);
    for (QAction* bountyAction : findChildren<QAction*>()) {
        connect(bountyAction, &QAction::triggered, this,
                [bountyInteractionSounds] { bountyInteractionSounds->actionTriggered(); });
    }
    for (QComboBox* bountyCombo : findChildren<QComboBox*>()) {
        connect(bountyCombo, QOverload<int>::of(&QComboBox::activated), this,
                [](int) { QApplication::beep(); });
    }
    if (view) {
        connect(view, &QAbstractItemView::clicked, this,
                [](const QModelIndex&) { QApplication::beep(); });
    }

    // Snow remains a light, transparent overlay and never blocks interaction.
    auto* bountySnow = new BountyUI::SnowOverlay(this);
    bountySnow->setGeometry(rect());
    bountySnow->show();
    bountySnow->raise();

    // A one-time branded opening animation fades into the dashboard.
    QTimer::singleShot(160, this, [this] {
        auto* bountyIntro = new BountyUI::IntroOverlay(this);
        bountyIntro->begin();
    });
    // BOUNTY_WINTER_EXPERIENCE_END
}
'@
    if (-not $mainWindow.Contains($constructorAnchor)) { throw 'MainWindow constructor end not found for winter experience.' }
    $mainWindow = $mainWindow.Replace($constructorAnchor, $constructorPatch)
    Write-Utf8 $mainWindowPath $mainWindow
}

# The cat feature is removed from Appearance settings, not merely hidden on the home screen.
$appearancePath = Join-Path $root 'launcher/ui/widgets/AppearanceWidget.cpp'
$appearance = [System.IO.File]::ReadAllText($appearancePath)
if (-not $appearance.Contains('// BOUNTY_DISABLE_CAT_FEATURE')) {
    $setupAnchor = '    m_ui->setupUi(this);'
    $setupPatch = @'
    m_ui->setupUi(this);

    // BOUNTY_DISABLE_CAT_FEATURE — remove cat pack selection, controls and preview.
    m_ui->catPackLabel->hide();
    m_ui->catPackComboBox->hide();
    m_ui->catPackFolder->hide();
    m_ui->catSettingsBox->hide();
    m_ui->catPreview->hide();
    m_ui->icon10->hide();
    APPLICATION->settings()->set("EnableCat", false);
    APPLICATION->settings()->set("TheCat", false);
'@
    if (-not $appearance.Contains($setupAnchor)) { throw 'AppearanceWidget setup anchor not found for cat removal.' }
    $appearance = $appearance.Replace($setupAnchor, $setupPatch.TrimEnd())

    $loadAnchor = '        loadSettings();'
    $loadPatch = @'
        loadSettings();
        m_ui->enableCatCheckBox->setChecked(false);
        m_ui->catOpacitySlider->setValue(100);
        m_ui->catFitComboBox->setCurrentIndex(0);
        APPLICATION->settings()->set("EnableCat", false);
        APPLICATION->settings()->set("TheCat", false);
'@
    if (-not $appearance.Contains($loadAnchor)) { throw 'AppearanceWidget loadSettings anchor not found.' }
    $appearance = $appearance.Replace($loadAnchor, $loadPatch.TrimEnd())

    $oldCatApply = @'
    const bool catEnabled = m_ui->enableCatCheckBox->isChecked();
    settings->set("EnableCat", catEnabled);
    if (!catEnabled) {
        settings->set("TheCat", false);
    }
    settings->set("CatOpacity", m_ui->catOpacitySlider->value());
    auto catFit = m_ui->catFitComboBox->currentIndex();
    settings->set("CatFit", catFit == 0 ? "fit" : catFit == 1 ? "fill" : "strech");
'@
    $newCatApply = @'
    // BOUNTY_DISABLE_CAT_FEATURE — this background option is permanently disabled.
    settings->set("EnableCat", false);
    settings->set("TheCat", false);
'@
    if (-not $appearance.Contains($oldCatApply)) { throw 'AppearanceWidget cat settings block not found.' }
    $appearance = $appearance.Replace($oldCatApply, $newCatApply.TrimEnd())
    Write-Utf8 $appearancePath $appearance
}

Write-Host 'BOUNTY winter animation, interaction feedback and cat-feature removal applied.'
