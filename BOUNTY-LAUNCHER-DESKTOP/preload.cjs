const { contextBridge, ipcRenderer } = require("electron");

const invoke = (channel) => (...args) => ipcRenderer.invoke(channel, ...args);

contextBridge.exposeInMainWorld("bounty", {
  bootstrap: invoke("app:bootstrap"),
  overlayBootstrap: invoke("overlay:bootstrap"),
  hideOverlay: invoke("overlay:hide"),
  completeOverlayIntro: invoke("overlay:setup-complete"),
  setOverlayHotkey: invoke("overlay:set-hotkey"),
  beginOverlayHotkeyCapture: invoke("overlay:begin-hotkey-capture"),
  endOverlayHotkeyCapture: invoke("overlay:end-hotkey-capture"),
  versions: invoke("app:versions"),
  saveSettings: invoke("settings:save"),
  openInstancesFolder: invoke("settings:open-folder"),
  createInstance: invoke("instances:create"),
  renameInstance: invoke("instances:rename"),
  deleteInstance: invoke("instances:delete"),
  selectInstance: invoke("instances:select"),
  installInstance: invoke("task:install-instance"),
  launchInstance: invoke("task:launch-instance"),
  installProject: invoke("task:install-project"),
  cancelTask: invoke("task:cancel"),
  resumeTask: invoke("task:resume"),
  searchProjects: invoke("mods:search"),
  chooseSkin: invoke("skin:choose"),
  getSkin: invoke("skin:get"),
  saveSkin: invoke("skin:save"),
  exportSkinPreview: invoke("skin:export-preview"),
  showLicenses: invoke("license:show"),
  minimize: invoke("window:minimize"),
  toggleMaximize: invoke("window:toggle-maximize"),
  close: invoke("window:close"),
  onLauncherError(callback) {
    const listener = (_event, error) => callback(error);
    ipcRenderer.on("launcher:error", listener);
    return () => ipcRenderer.removeListener("launcher:error", listener);
  },
  onTaskUpdate(callback) {
    const listener = (_event, task) => callback(task);
    ipcRenderer.on("task:update", listener);
    return () => ipcRenderer.removeListener("task:update", listener);
  },
});