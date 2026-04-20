import { defineConfig } from "wxt";

export default defineConfig({
  browser: "chrome",
  manifestVersion: 3,
  manifest: {
    name: "MentorOS Student",
    short_name: "MentorOS",
    description:
      "Chromebook-first student supervisor for MentorOS Alpha sessions.",
    action: {
      default_title: "MentorOS Student",
    },
    icons: {
      "16": "icons/icon-16.png",
      "32": "icons/icon-32.png",
      "48": "icons/icon-48.png",
      "128": "icons/icon-128.png",
    },
    permissions: ["alarms", "storage", "tabs", "declarativeNetRequest"],
    host_permissions: ["http://*/*", "https://*/*"],
    declarative_net_request: {
      rule_resources: [
        {
          id: "mentoros_off_task_domains",
          enabled: true,
          path: "dnr/off-task-rules.json",
        },
      ],
    },
  },
});
