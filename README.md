# Mail Forwarder

A small IMAP-to-SMTP mail forwarding service that runs as a user-level systemd service.

## Installation

Run `make install`, then edit `~/.config/mail-forwarder/credentials` with the IMAP and SMTP settings.

Enable and start the service after configuring credentials:

```sh
systemctl --user enable --now mail-forwarder.service
```

Check service status and follow logs with:

```sh
systemctl --user status mail-forwarder.service
journalctl --user -u mail-forwarder.service -f
```

For a server where forwarding must continue after logout and start after reboot, enable lingering once with administrator privileges:

```sh
sudo loginctl enable-linger "$USER"
```

## Uninstallation

Use `make uninstall` to stop the service and remove the installed program and unit. It preserves credentials and state. Use `make purge` to uninstall and delete the saved credentials and forwarding state.
