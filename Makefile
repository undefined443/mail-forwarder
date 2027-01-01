PROGRAM_DIR := $(HOME)/.local/lib/mail-forwarder
CONFIG_DIR := $(HOME)/.config/mail-forwarder
UNIT_DIR := $(HOME)/.config/systemd/user
STATE_HOME := $(if $(XDG_STATE_HOME),$(XDG_STATE_HOME),$(HOME)/.local/state)
STATE_DIR := $(STATE_HOME)/mail-forwarder

.PHONY: install uninstall purge

install:
	install -Dm755 forward.py "$(PROGRAM_DIR)/forward.py"
	install -Dm644 mail-forwarder.service "$(UNIT_DIR)/mail-forwarder.service"
	install -d -m700 "$(CONFIG_DIR)"
	if [ ! -e "$(CONFIG_DIR)/credentials" ]; then install -m600 credentials.example "$(CONFIG_DIR)/credentials"; fi
	systemctl --user daemon-reload

uninstall:
	-systemctl --user disable --now mail-forwarder.service
	rm -f "$(UNIT_DIR)/mail-forwarder.service"
	rm -rf "$(PROGRAM_DIR)"
	systemctl --user daemon-reload

purge: uninstall
	rm -rf "$(CONFIG_DIR)" "$(STATE_DIR)"
