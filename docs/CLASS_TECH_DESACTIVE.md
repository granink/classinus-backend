# class-tech is disabled on purpose

[English version] · [Français](CLASS_TECH_DESACTIVE.fr.md)

The diagnostic tool server `class-tech` (MCP server name `diagnostic_classtech`, variable `CLASSTECH_URL_MCP`) was **disabled voluntarily by the project owner**. It is not a bug and must not be repaired.

What this looks like from the outside, and is expected:

- The Coolify application `class-tech` is stopped (`exited`, shown as unhealthy).
- The default address `https://class-tech.up.railway.app/mcp/diagnostic` answers 404.
- The production logs contain an `ERREUR MCP listing (diagnostic_classtech)` line with "Not Found". Classinus keeps working without it, as the chat never waits for a tool server that is down.

Rules for anyone working in this repository:

- Do not restart, redeploy or recreate `class-tech`, and do not change `CLASSTECH_URL_MCP` to make the error disappear.
- Do not list it as a defect in an audit of limits or health.
- Re-enabling it is a decision of the project owner only, given in writing.
