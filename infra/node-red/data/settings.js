/**
 * Node-RED settings for the Smart City Digital Twin processing layer.
 * The MQTT broker credentials in flows_cred.json are stored unencrypted so the
 * stack runs out-of-the-box; set a real `credentialSecret` for production.
 */
module.exports = {
    flowFile: "flows.json",
    credentialSecret: false,           // keep flows_cred.json human-editable
    uiPort: process.env.NODE_RED_PORT || 1880,
    diagnostics: { enabled: true, ui: true },
    runtimeState: { enabled: false, ui: false },
    logging: {
        console: { level: "info", metrics: false, audit: false },
    },
    exportGlobalContextKeys: false,
    functionGlobalContext: {},
    editorTheme: {
        projects: { enabled: false },
        header: { title: "Smart City — Processing" },
    },
};
