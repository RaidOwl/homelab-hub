"""add devices and device_addresses tables for LAN discovery

Revision ID: 009_add_lan_devices
Revises: 008_add_mac_address
Create Date: 2026-12-21

"""
from alembic import op
import sqlalchemy as sa


revision = "009_add_lan_devices"
down_revision = "008_add_mac_address"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "devices",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("mac_address", sa.Text, nullable=False, unique=True),
        sa.Column("alias", sa.Text),
        sa.Column("hostname", sa.Text),
        sa.Column("hostname_source", sa.Text),
        sa.Column("vendor", sa.Text),
        sa.Column("device_type", sa.Text),
        sa.Column("device_type_source", sa.Text),
        sa.Column("icon", sa.Text),
        sa.Column("role", sa.Text, nullable=False, server_default="host"),
        sa.Column("parent_id", sa.Integer, sa.ForeignKey("devices.id", ondelete="SET NULL")),
        sa.Column("parent_port", sa.Text),
        sa.Column("parent_source", sa.Text),
        sa.Column("parent_locked", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("management_ip", sa.Text),
        sa.Column("snmp_community", sa.Text),
        sa.Column("snmp_version", sa.Text),
        sa.Column("hardware_id", sa.Integer, sa.ForeignKey("hardware.id", ondelete="SET NULL")),
        sa.Column("vm_id", sa.Integer, sa.ForeignKey("vms.id", ondelete="SET NULL")),
        sa.Column("first_seen", sa.DateTime),
        sa.Column("last_seen", sa.DateTime),
        sa.Column("online", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.current_timestamp()),
        if_not_exists=True,
    )
    op.create_table(
        "device_addresses",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("device_id", sa.Integer, sa.ForeignKey("devices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("family", sa.Integer, nullable=False),
        sa.Column("address", sa.Text, nullable=False),
        sa.Column("scope", sa.Text),
        sa.Column("source", sa.Text),
        sa.Column("first_seen", sa.DateTime),
        sa.Column("last_seen", sa.DateTime),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.current_timestamp()),
        sa.UniqueConstraint("device_id", "address", name="uq_device_address"),
        if_not_exists=True,
    )
    op.create_index("ix_device_addresses_address", "device_addresses", ["address"], if_not_exists=True)


def downgrade():
    op.drop_index("ix_device_addresses_address", table_name="device_addresses")
    op.drop_table("device_addresses")
    op.drop_table("devices")
