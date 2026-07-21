// === GameMode — Fullscreen Window Monitor ==============================
// Installed as a KWin Script.  Detects when a window enters/leaves
// fullscreen mode and notifies the GameMode Python service via D-Bus.
// =======================================================================

var DBUS_SERVICE = "org.kde.gamemode.Detector";
var DBUS_PATH    = "/Detector";
var DBUS_IFACE   = "org.kde.gamemode.Detector";

var wasFullscreen = false;
var timer = null;

// -----------------------------------------------------------------------
//  Global shortcut (F12) — toggle GameMode manually
// -----------------------------------------------------------------------
registerShortcut("gamemode-toggle", "GameMode Ac/Kapat", "F12", function() {
    try {
        var bus = DBus.sessionBus();
        var svc = bus.object(DBUS_SERVICE, DBUS_PATH, DBUS_IFACE);
        svc.onToggle();
    } catch (e) {
        // Python service not running
    }
});

// -----------------------------------------------------------------------
//  Helpers
// -----------------------------------------------------------------------

function isClientFullscreen(client) {
    if (!client) return false;
    // Geometry-based check – a client that covers the whole screen
    // (including screen edges) is likely a fullscreen game.
    try {
        var geo = client.frameGeometry;
        if (!geo) return false;
        var screen = workspace.clientArea(KWin.FullScreenArea, client.screen, KWin.VirtualDesktopArea);
        return geo.x === screen.x && geo.y === screen.y &&
               geo.width >= screen.width && geo.height >= screen.height;
    } catch (e) {
        return false;
    }
}

function notifyPython(active) {
    try {
        var bus = DBus.sessionBus();
        var svc = bus.object(DBUS_SERVICE, DBUS_PATH, DBUS_IFACE);
        if (active) {
            svc.onGameStarted();
        } else {
            svc.onGameEnded();
        }
    } catch (e) {
        // Python service not available – detection will use xprop fallback.
    }
}

function checkClient(client) {
    var fullscreen = isClientFullscreen(client);
    if (fullscreen && !wasFullscreen) {
        wasFullscreen = true;
        notifyPython(true);
        // Start a periodic check so we detect when the game closes
        if (timer) timer.running = false;
        timer = setInterval(function() {
            var clients = workspace.clientList();
            var stillFull = false;
            for (var i = 0; i < clients.length; ++i) {
                if (isClientFullscreen(clients[i])) {
                    stillFull = true;
                    break;
                }
            }
            if (!stillFull) {
                wasFullscreen = false;
                notifyPython(false);
                timer.running = false;
                timer = null;
            }
        }, 2000);
    }
}

// -----------------------------------------------------------------------
//  Initialisation
// -----------------------------------------------------------------------

workspace.clientActivated.connect(function(client) {
    checkClient(client);
});

// Also check on new clients being added
workspace.clientAdded.connect(function(client) {
    if (isClientFullscreen(client) && !wasFullscreen) {
        wasFullscreen = true;
        notifyPython(true);
    }
});
