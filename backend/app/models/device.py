"""Network devices discovered on the LAN (or added by hand).

A Device is identified by its MAC address. It can hold several IPv4 and IPv6
addresses (DeviceAddress), and points at the device it hangs from in the
physical topology (router <- switch <- device) through ``parent_id``.

Fields that can come from more than one discovery source keep a ``*_source``
column, so that a lower-priority source never overwrites a better value.
Priority, highest first: manual > technitium > unifi > snmp > mdns/dns > arp.
"""
import re
from datetime import datetime, timezone

from .base import db, BaseMixin

# Discovery sources, highest priority first.
SOURCE_PRIORITY = ["manual", "technitium", "unifi", "snmp", "lldp", "mdns", "dns", "netbios", "ndp", "arp", "oui"]

# Roles drive the shape of the LAN map.
ROLES = ["router", "switch", "ap", "host"]

_MAC_RE = re.compile(r"^[0-9a-f]{12}$")


def normalize_mac(mac: str | None) -> str | None:
    """Return a MAC as ``aa:bb:cc:dd:ee:ff``, or None if it is not a valid MAC."""
    if not mac:
        return None
    raw = re.sub(r"[^0-9a-fA-F]", "", mac).lower()
    if not _MAC_RE.match(raw):
        return None
    return ":".join(raw[i:i + 2] for i in range(0, 12, 2))


def source_rank(source: str | None) -> int:
    """Lower is better. Unknown sources rank last."""
    if source in SOURCE_PRIORITY:
        return SOURCE_PRIORITY.index(source)
    return len(SOURCE_PRIORITY)


def _now():
    return datetime.now(timezone.utc)


class Device(BaseMixin, db.Model):
    __tablename__ = "devices"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    mac_address = db.Column(db.Text, nullable=False, unique=True)

    # Names. ``alias`` is only ever set by the user and always wins on display.
    alias = db.Column(db.Text)
    hostname = db.Column(db.Text)
    hostname_source = db.Column(db.Text)

    vendor = db.Column(db.Text)            # from the MAC OUI
    device_type = db.Column(db.Text)       # nas, server, phone, tv, printer...
    device_type_source = db.Column(db.Text)
    icon = db.Column(db.Text)              # icon slug or uploaded image; empty = auto from vendor/type

    role = db.Column(db.Text, nullable=False, default="host")  # router | switch | ap | host

    # Physical topology: the device this one is connected to, and on which port.
    parent_id = db.Column(db.Integer, db.ForeignKey("devices.id", ondelete="SET NULL"))
    parent_port = db.Column(db.Text)
    parent_source = db.Column(db.Text)
    parent_locked = db.Column(db.Boolean, nullable=False, default=False)  # user placed it by hand

    # SNMP settings for switches/routers that can be polled for MAC tables and LLDP.
    management_ip = db.Column(db.Text)
    snmp_community = db.Column(db.Text)
    snmp_version = db.Column(db.Text)      # "2c" (default) or "3"

    # Optional link to the existing hand-made inventory.
    hardware_id = db.Column(db.Integer, db.ForeignKey("hardware.id", ondelete="SET NULL"))
    vm_id = db.Column(db.Integer, db.ForeignKey("vms.id", ondelete="SET NULL"))

    first_seen = db.Column(db.DateTime, default=_now)
    last_seen = db.Column(db.DateTime)
    online = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.Text)

    addresses = db.relationship(
        "DeviceAddress", backref="device", lazy="select", cascade="all, delete-orphan",
        order_by="DeviceAddress.family, DeviceAddress.address",
    )
    children = db.relationship("Device", backref=db.backref("parent", remote_side=[id]), lazy="select")

    @property
    def display_name(self) -> str:
        return self.alias or self.hostname or self.mac_address

    def ipv4(self) -> list[str]:
        return [a.address for a in self.addresses if a.family == 4]

    def ipv6(self) -> list[str]:
        return [a.address for a in self.addresses if a.family == 6]

    def set_field(self, field: str, value, source: str) -> bool:
        """Set ``field`` from ``source`` unless a better source already set it.

        Only for fields with a matching ``<field>_source`` column. Returns True
        if the value was written.
        """
        if value in (None, ""):
            return False
        if field == "parent_id" and self.parent_locked:
            return False
        src_col = "parent_source" if field == "parent_id" else f"{field}_source"
        current = getattr(self, src_col)
        if getattr(self, field) not in (None, "") and source_rank(source) > source_rank(current):
            return False
        setattr(self, field, value)
        setattr(self, src_col, source)
        return True

    def to_dict(self, with_addresses: bool = True) -> dict:
        result = super().to_dict()
        result.pop("snmp_community", None)  # never send secrets to the browser
        result["has_snmp_community"] = bool(self.snmp_community)
        result["display_name"] = self.display_name
        if with_addresses:
            result["ipv4"] = self.ipv4()
            result["ipv6"] = self.ipv6()
            result["addresses"] = [a.to_dict() for a in self.addresses]
        return result


class DeviceAddress(BaseMixin, db.Model):
    __tablename__ = "device_addresses"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    family = db.Column(db.Integer, nullable=False)  # 4 or 6
    address = db.Column(db.Text, nullable=False)
    scope = db.Column(db.Text)                       # ipv6: link-local | ula | global
    source = db.Column(db.Text)                      # arp, ndp, technitium, unifi, manual...
    first_seen = db.Column(db.DateTime, default=_now)
    last_seen = db.Column(db.DateTime)

    __table_args__ = (
        db.UniqueConstraint("device_id", "address", name="uq_device_address"),
        db.Index("ix_device_addresses_address", "address"),
    )
