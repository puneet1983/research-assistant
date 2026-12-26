# Data Research Assistant: MCP Server & Secure Tunnel Runbook

**Environment:** Windows 11 · Python MCP Server · OpenAI Secure MCP
Tunnel

## Purpose

This runbook explains how to start the local Data Research Assistant MCP
server, create or reuse an OpenAI Secure MCP Tunnel, connect the tunnel
client to the local MCP endpoint, and verify readiness before connecting
a supported OpenAI client.

## 1. Architecture overview

The Python MCP server runs locally on your Windows machine.
`tunnel-client.exe` runs on the same machine and establishes an outbound
connection to OpenAI. Requests arriving through the OpenAI-hosted tunnel
are forwarded by the tunnel client to the local MCP server. No inbound
port-forwarding is required.

``` text
ChatGPT or another supported OpenAI client
                 |
                 v
       OpenAI Secure MCP Tunnel
                 |
                 v
 Windows tunnel-client.exe
                 |
                 v
 Python MCP server
 http://127.0.0.1:8787/mcp
                 |
                 v
 Research tools, Skills registry,
 and SQLite evidence store
```

## 2. One-time prerequisites

-   Python environment and project dependencies installed.
-   The project starts successfully with `python -m server.main`.
-   An OpenAI Platform tunnel created in the intended organization.
-   A `tunnel_id` copied from Platform.
-   A restricted runtime API key with **Tunnels Read** and **Tunnels
    Use** permissions.
-   The Windows `tunnel-client.exe`, downloaded from the official OpenAI
    release or built from the official repository.
-   The tunnel and ChatGPT workspace association configured where the
    Platform workflow requires it.

## 3. Create the tunnel in OpenAI Platform

1.  Open [OpenAI Platform --
    Tunnels](https://platform.openai.com/settings/organization/tunnels).
2.  Select the intended Platform organization.
3.  Create a tunnel named `data-research-assistant`.
4.  If the interface offers workspace association, associate the
    intended ChatGPT workspace.
5.  For a development laptop with a changing public IP, leave **Restrict
    client network access** disabled unless you have a stable egress IP
    and a deliberate allowlist policy.
6.  Copy the `tunnel_id`. It identifies the tunnel; it is not an API
    secret.
7.  Create a restricted runtime API key with:
    -   Tunnels Read: enabled
    -   Tunnels Use: enabled
8.  Do not use an admin key as the long-running runtime credential.

## 4. Start the local Python MCP server

Open **PowerShell window 1** and change to the project directory:

``` powershell
cd C:\Users\punee\Desktop\Puneet_Doc\AI_Project\data-research-assistant
python -m server.main
```

Leave this terminal open. Confirm that the server starts and listens on
port `8787`.

The local MCP endpoint used by the tunnel client is:

``` text
http://127.0.0.1:8787/mcp
```

**Important:** Do not test this endpoint by opening it as a normal web
page in Chrome. It is an MCP endpoint and expects MCP protocol requests.
Use MCP Inspector or another compatible MCP client to test it.

## 5. Configure and start `tunnel-client`

Open **PowerShell window 2** in the folder containing
`tunnel-client.exe`. Keep the Python server running in window 1.

### 5.1 Verify the client and its CLI syntax

``` powershell
.\tunnel-client.exe --version
.\tunnel-client.exe help quickstart
.\tunnel-client.exe help samples
```

Use the help output from your exact binary as the source of truth. CLI
samples and flags can evolve between releases.

### 5.2 Set the runtime API key

``` powershell
$env:CONTROL_PLANE_API_KEY = Read-Host "Enter runtime API key"
```

Enter the restricted runtime key at the prompt. Do not paste it into
chat or screenshots, or put it in source code or a checked-in
configuration file. The `$env:` variable is scoped to the current
PowerShell session and child processes. If you open a new terminal, set
it again.

Verify that the variable is present without displaying its value:

``` powershell
if ($env:CONTROL_PLANE_API_KEY) {
    Write-Host "Runtime API key is configured"
} else {
    Write-Host "Runtime API key is missing"
}
```

### 5.3 Create a local profile

The local MCP server uses Streamable HTTP at
`http://127.0.0.1:8787/mcp`.

Choose the sample recommended by the current `quickstart` or
`help samples` output for a local HTTP MCP server with the appropriate
authentication arrangement. The following command reflects the profile
pattern used during this setup. If your installed version lists a
different matching sample, use that sample instead.

``` powershell
.\tunnel-client.exe init `
  --sample sample_mcp_with_dcr `
  --profile data-research `
  --tunnel-id "YOUR_TUNNEL_ID" `
  --mcp-server-url "http://127.0.0.1:8787/mcp"
```

Replace `YOUR_TUNNEL_ID` with the ID copied from OpenAI Platform. Do not
include the runtime API key in this command.

**Note:** Confirm the sample name and flags against the help output of
the exact `tunnel-client.exe` version you built or downloaded.

### 5.4 Run diagnostics

``` powershell
.\tunnel-client.exe doctor --profile data-research --explain
```

Resolve failed checks before continuing. Confirm that the runtime API
key is accepted, the tunnel ID is valid, and the local MCP server URL is
configured correctly and reachable.

### 5.5 Start the tunnel client

``` powershell
.\tunnel-client.exe run --profile data-research
```

Leave this process running. Tool discovery and MCP calls through the
tunnel depend on a healthy, running tunnel-client process.

## 6. Verify tunnel readiness

-   Keep both PowerShell windows open:

    -   Window 1: `python -m server.main`
    -   Window 2: `tunnel-client.exe run --profile data-research`

-   Re-run diagnostics when troubleshooting:

    ``` powershell
    .\tunnel-client.exe doctor --profile data-research --explain
    ```

-   If the client prints a health URL, use its documented readiness
    endpoint (for example, `/readyz`) as described by that client
    version.

-   Confirm the tunnel is visible in OpenAI Platform and associated with
    the intended ChatGPT workspace, where applicable.

## 7. Connect the tunnel in ChatGPT

The exact labels can vary by account, workspace and product rollout.

1.  Open ChatGPT settings or the Plugins / Apps area.
2.  Choose the option to add a custom MCP server or custom app.
3.  Choose **Tunnel** as the connection type, if offered.
4.  Select the existing `data-research-assistant` tunnel or provide its
    `tunnel_id` if prompted.
5.  Configure MCP-server authentication according to the actual server
    configuration. **Tunnel authentication and MCP-server authentication
    are separate concerns.**
6.  Review the risk warning and create the app/plugin if the account and
    workspace allow it.
7.  Inspect the discovered tools and make a safe test call, such as
    `list_skills`.

Availability is account- and workspace-dependent. Seeing a custom MCP
option in the interface does not by itself guarantee that the workspace
has permission to create or use the connection.

## 8. Daily startup checklist

-   [ ] Open PowerShell window 1 and start the Python MCP server.
-   [ ] Open PowerShell window 2 in the folder containing
    `tunnel-client.exe`.
-   [ ] Set `CONTROL_PLANE_API_KEY` again if this is a new PowerShell
    session.
-   [ ] Optionally run `doctor --profile data-research --explain`.
-   [ ] Run `tunnel-client.exe run --profile data-research` and leave it
    running.
-   [ ] Use ChatGPT only after both the Python server and tunnel client
    are running.

## 9. Troubleshooting

### Browser shows `Not Acceptable` or `text/event-stream` at `/mcp`

This is expected when opening the MCP endpoint directly in a browser.
Use MCP Inspector or another compatible MCP client.

### `control_plane_api_key` check fails

-   Confirm `CONTROL_PLANE_API_KEY` is set in the same PowerShell
    session.
-   Confirm the credential is a runtime key, not a ChatGPT password or
    unrelated project key.
-   Confirm it has Tunnels Read and Tunnels Use permissions.
-   Re-enter it using `Read-Host`; never print the secret value.

### Tunnel is not visible in ChatGPT

Check workspace association, tunnel permissions, and whether the ChatGPT
workspace permits custom MCP apps.

### Tool discovery or calls fail

Confirm both processes are running. Run `doctor` again and check that
the local MCP endpoint is reachable from the tunnel-client host.

### A new PowerShell window loses the key

This is expected: variables set with `$env:` are session-scoped. Set the
key again in the new PowerShell window.

## 10. Security notes

-   Never share runtime API keys, admin keys, or secret values in
    screenshots or chat.
-   Use a restricted runtime key with only the tunnel permissions
    required to run the client.
-   Do not commit secrets or local profile files containing secret
    values to Git.
-   Secure MCP Tunnel uses an outbound connection; do not open an
    inbound firewall port for this purpose.
-   Treat fetched research content as untrusted input and validate
    sources and claims before including them in reports.

## 11. Official references

-   [Secure MCP Tunnel
    guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)
-   [OpenAI tunnel-client
    repository](https://github.com/openai/tunnel-client)
-   [Tunnel-client
    onboarding](https://github.com/openai/tunnel-client/blob/master/docs/onboarding.md)
-   [Tunnel-client configuration
    reference](https://github.com/openai/tunnel-client/blob/master/docs/configuration.md)
-   [OpenAI Platform --
    Tunnels](https://platform.openai.com/settings/organization/tunnels)
-   [OpenAI Platform -- API
    keys](https://platform.openai.com/settings/organization/api-keys)
