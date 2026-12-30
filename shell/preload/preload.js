const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("myagent", {
  sendChat: (payload) => ipcRenderer.invoke("engine:sendChat", payload),
  resolveApproval: (payload) => ipcRenderer.invoke("engine:resolveApproval", payload),
  cancel: (session_id) => ipcRenderer.invoke("engine:cancel", { session_id }),
  reloadAgents: () => ipcRenderer.invoke("engine:reload"),
  runUserCommand: (command) => ipcRenderer.invoke("computer:runUserCommand", { command }),
  transcribeAudio: (payload) => ipcRenderer.invoke("voice:transcribe", payload),
  connectLiveDesktop: () => ipcRenderer.invoke("desktop:connect"),
  duetGetState: () => ipcRenderer.invoke("duet:getState"),
  duetUpdateDraft: (payload) => ipcRenderer.invoke("duet:updateDraft", payload),
  duetResolveDraft: (payload) => ipcRenderer.invoke("duet:resolveDraft", payload),
  duetCreateJob: (payload) => ipcRenderer.invoke("duet:createJob", payload),
  duetCancelJob: (job_id) => ipcRenderer.invoke("duet:cancelJob", { job_id }),
  duetRunJobNow: (job_id) => ipcRenderer.invoke("duet:runJobNow", { job_id }),
  duetRunQueueTask: (task_id) => ipcRenderer.invoke("duet:runQueueTask", { task_id }),
  duetDismissQueueTask: (task_id) => ipcRenderer.invoke("duet:dismissQueueTask", { task_id }),
  duetSetTrust: (category, level) => ipcRenderer.invoke("duet:setTrust", { category, level }),
  duetToggleConnector: (id, enabled) => ipcRenderer.invoke("duet:toggleConnector", { id, enabled }),
  duetSaveConnector: (payload) => ipcRenderer.invoke("duet:saveConnector", payload),
  duetDeleteConnector: (id) => ipcRenderer.invoke("duet:deleteConnector", { id }),
  channelConfigureTelegram: (payload) => ipcRenderer.invoke("channel:configureTelegram", payload),
  channelConfigureWhatsapp: (payload) => ipcRenderer.invoke("channel:configureWhatsapp", payload),
  channelRegeneratePairing: (channel) => ipcRenderer.invoke("channel:regeneratePairing", { channel }),
  channelRevokePeer: (channel, peer_id) => ipcRenderer.invoke("channel:revokePeer", { channel, peer_id }),
  channelApprovePending: (channel, peer_id) => ipcRenderer.invoke("channel:approvePending", { channel, peer_id }),
  channelDismissPending: (channel, peer_id) => ipcRenderer.invoke("channel:dismissPending", { channel, peer_id }),
  channelConfigureWebRemote: (payload) => ipcRenderer.invoke("channel:configureWebRemote", payload),
  channelRegenerateWebToken: () => ipcRenderer.invoke("channel:regenerateWebToken"),
  openExternal: (url) => ipcRenderer.invoke("shell:openExternal", { url }),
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
  updaterGetState: () => ipcRenderer.invoke("updater:getState"),
  updaterCheckNow: () => ipcRenderer.invoke("updater:checkNow"),
  updaterApplyNow: () => ipcRenderer.invoke("updater:applyNow"),
  updaterDeferToQuit: () => ipcRenderer.invoke("updater:deferToQuit"),
  submitFeedback: (payload) => ipcRenderer.invoke("feedback:submit", payload),
  listFeedback: () => ipcRenderer.invoke("feedback:list"),
  onUpdaterState: (callback) => {
    const listener = (_ev, data) => callback(data);
    ipcRenderer.on("updater:state", listener);
    return () => ipcRenderer.removeListener("updater:state", listener);
  },
});
