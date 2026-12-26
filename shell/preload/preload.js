const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("myagent", {
  sendChat: (payload) => ipcRenderer.invoke("engine:sendChat", payload),
  resolveApproval: (payload) => ipcRenderer.invoke("engine:resolveApproval", payload),
  cancel: (session_id) => ipcRenderer.invoke("engine:cancel", { session_id }),
  reloadAgents: () => ipcRenderer.invoke("engine:reload"),
  runUserCommand: (command) => ipcRenderer.invoke("computer:runUserCommand", { command }),
  transcribeAudio: (payload) => ipcRenderer.invoke("voice:transcribe", payload),
  connectLiveDesktop: () => ipcRenderer.invoke("desktop:connect"),
  getDefaultProjectsRoot: () => ipcRenderer.invoke("projects:defaultRoot"),
  pickFolder: () => ipcRenderer.invoke("projects:pickFolder"),
  createProjectFolder: (payload) => ipcRenderer.invoke("projects:createFolder", payload),
  getProjectState: () => ipcRenderer.invoke("projects:getState"),
  createProject: (payload) => ipcRenderer.invoke("projects:create", payload),
  openProject: (payload) => ipcRenderer.invoke("projects:open", payload),
  pickFiles: () => ipcRenderer.invoke("files:pick"),
  listUploads: () => ipcRenderer.invoke("files:listUploads"),
  deleteUpload: (name) => ipcRenderer.invoke("files:deleteUpload", { name }),
  onEvent: (callback) => {
    const listener = (_ev, data) => callback(data);
    ipcRenderer.on("engine:event", listener);
    return () => ipcRenderer.removeListener("engine:event", listener);
  },
  onOverlayUpdate: (callback) => {
    const listener = (_ev, data) => callback(data);
    ipcRenderer.on("overlay:update", listener);
    return () => ipcRenderer.removeListener("overlay:update", listener);
  },
});
