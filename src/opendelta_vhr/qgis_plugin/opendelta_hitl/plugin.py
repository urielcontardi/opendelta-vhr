# SPDX-License-Identifier: GPL-3.0-or-later
"""PyQGIS HITL Plugin for reviewing versioned OpenDelta-VHR DeltaPacks (.gpkg) & COGs.

Allows OEMA environmental analysts to:
1. Load a DeltaPack .gpkg (base_ref_v0_immutable, delta_polygons_v1, base_ref_v1_candidate)
   together with corregistered CBERS-4A 2m & Sentinel-2 COGs into organized QGIS layer groups.
2. Inspect each candidate delta polygon and record APROVAR / REJEITAR / ANEXAR PROTOCOLO
   ESTADUAL into a SHA-256 hash-chained audit trail (`hitl_audit_log.jsonl`) and update the
   `hitl_status` / `protocolo_oema` columns on `delta_polygons_v1`.
3. Never mutates `base_ref_v0_immutable` and never performs automated OCR legal decisions.
"""

from __future__ import annotations

from pathlib import Path

from .audit_log import append_hitl_decision

try:
    from qgis.core import (
        QgsFillSymbol,
        QgsProject,
        QgsRasterLayer,
        QgsVectorLayer,
    )
    from qgis.PyQt.QtCore import Qt
    from qgis.PyQt.QtWidgets import (
        QAction,
        QDockWidget,
        QFileDialog,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMessageBox,
        QPushButton,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )

    HAS_QGIS = True
except ImportError:
    HAS_QGIS = False


class OpenDeltaHITLPlugin:
    """QGIS Plugin controller for Human-in-the-Loop DeltaPack validation."""

    def __init__(self, iface) -> None:
        self.iface = iface
        self.action = None
        self.dock = None
        self.current_gpkg: Path | None = None
        self.delta_layer = None

    def initGui(self) -> None:  # noqa: N802
        if not HAS_QGIS:
            return
        self.action = QAction("OpenDelta-VHR HITL", self.iface.mainWindow())
        self.action.triggered.connect(self.toggle_dock)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("&OpenDelta-VHR", self.action)

    def unload(self) -> None:
        if not HAS_QGIS:
            return
        if self.action:
            self.iface.removePluginMenu("&OpenDelta-VHR", self.action)
            self.iface.removeToolBarIcon(self.action)
        if self.dock:
            self.iface.removeDockWidget(self.dock)

    def toggle_dock(self) -> None:
        if not HAS_QGIS:
            return
        if self.dock is None:
            self.dock = self._build_dock()
            self.iface.addDockWidget(Qt.RightDockWidgetArea, self.dock)
        self.dock.show()

    def _build_dock(self):
        dock = QDockWidget("OpenDelta-VHR — Revisão HITL (OEMA)", self.iface.mainWindow())
        panel = QWidget()
        layout = QVBoxLayout(panel)

        info = QLabel(
            "<b>Fluxo HITL Auditável (GPL-3.0)</b><br>"
            "Base 2008 (v0) permanece imutável. Nenhuma decisão jurídica por OCR."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        btn_load = QPushButton("Carregar DeltaPack (.gpkg) + Rasters COG")
        btn_load.clicked.connect(self.load_deltapack_dialog)
        layout.addWidget(btn_load)

        self.analyst_input = QLineEdit()
        self.analyst_input.setPlaceholderText("Matrícula / ID do Analista OEMA (ex.: OEMA-BA-1042)")
        layout.addWidget(QLabel("Analista Responsável:"))
        layout.addWidget(self.analyst_input)

        self.protocol_input = QLineEdit()
        self.protocol_input.setPlaceholderText("Protocolo Estadual / Processo SEI (ex.: INEMA-2026/004812)")
        layout.addWidget(QLabel("Protocolo Estadual (OEMA):"))
        layout.addWidget(self.protocol_input)

        self.note_input = QTextEdit()
        self.note_input.setPlaceholderText("Parecer técnico sucinto sobre a evidência 2m CBERS-4A / S2 / SAR...")
        self.note_input.setMaximumHeight(90)
        layout.addWidget(QLabel("Nota Técnica:"))
        layout.addWidget(self.note_input)

        btn_row = QHBoxLayout()
        btn_approve = QPushButton("Aprovar Delta")
        btn_approve.clicked.connect(lambda: self.record_decision("APROVADO_HITL"))
        btn_reject = QPushButton("Rejeitar Delta")
        btn_reject.clicked.connect(lambda: self.record_decision("REJEITADO_HITL"))
        btn_proto = QPushButton("Anexar Protocolo")
        btn_proto.clicked.connect(lambda: self.record_decision("PROTOCOLO_ESTADUAL_ANEXADO"))
        btn_row.addWidget(btn_approve)
        btn_row.addWidget(btn_reject)
        btn_row.addWidget(btn_proto)
        layout.addLayout(btn_row)

        self.status_label = QLabel("Nenhum DeltaPack carregado.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        layout.addStretch()

        dock.setWidget(panel)
        return dock

    def load_deltapack_dialog(self) -> None:
        if not HAS_QGIS:
            return
        gpkg_str, _ = QFileDialog.getOpenFileName(
            self.iface.mainWindow(),
            "Selecionar DeltaPack OpenDelta-VHR",
            "",
            "GeoPackage (*.gpkg)",
        )
        if not gpkg_str:
            return
        self.load_deltapack(Path(gpkg_str))

    def load_deltapack(self, gpkg_path: Path) -> None:
        """Load vector layers from DeltaPack and any sibling GeoTIFF/COG rasters into QGIS."""
        if not HAS_QGIS:
            return
        self.current_gpkg = gpkg_path
        root = QgsProject.instance().layerTreeRoot()
        group = root.insertGroup(0, f"OpenDelta-VHR | {gpkg_path.stem}")

        # Load sibling GeoTIFF COGs (e.g., CBERS-4A 2m coregistered, S2 anchor/recent)
        for tif in sorted(gpkg_path.parent.glob("*.tif")):
            rlayer = QgsRasterLayer(str(tif), tif.stem)
            if rlayer.isValid():
                QgsProject.instance().addMapLayer(rlayer, False)
                group.addLayer(rlayer)

        layer_specs = [
            ("base_ref_v0_immutable", "Base v0 Imutável (2008)", "#00e5ff", "0.8"),
            ("prodes_alert_reference", "Alerta PRODES (Ref.)", "#facc15", "0.7"),
            ("delta_polygons_v1", "Delta v1 (Fila HITL)", "#ff3b30", "1.0"),
        ]
        for layer_name, title, stroke_hex, width in layer_specs:
            uri = f"{gpkg_path}|layername={layer_name}"
            vlayer = QgsVectorLayer(uri, title, "ogr")
            if vlayer.isValid():
                symbol = QgsFillSymbol.createSimple(
                    {"color": "0,0,0,0", "outline_color": stroke_hex, "outline_width": width}
                )
                vlayer.renderer().setSymbol(symbol)
                QgsProject.instance().addMapLayer(vlayer, False)
                group.addLayer(vlayer)
                if layer_name == "delta_polygons_v1":
                    self.delta_layer = vlayer
                    self.iface.setActiveLayer(vlayer)
                    self.iface.zoomToActiveLayer()

        self.status_label.setText(f"DeltaPack carregado: {gpkg_path.name}")

    def record_decision(self, decision: str) -> None:
        if not HAS_QGIS:
            return
        if self.current_gpkg is None or self.delta_layer is None:
            QMessageBox.warning(self.iface.mainWindow(), "OpenDelta-VHR", "Carregue um DeltaPack primeiro.")
            return
        analyst = self.analyst_input.text().strip()
        if not analyst:
            QMessageBox.warning(self.iface.mainWindow(), "OpenDelta-VHR", "Informe a matrícula do analista.")
            return

        selected = list(self.delta_layer.selectedFeatures())
        targets = selected if selected else list(self.delta_layer.getFeatures())
        if not targets:
            QMessageBox.information(self.iface.mainWindow(), "OpenDelta-VHR", "Nenhuma feição delta na camada.")
            return

        log_path = self.current_gpkg.parent / "hitl_audit_log.jsonl"
        protocol = self.protocol_input.text().strip()
        note = self.note_input.toPlainText().strip()

        self.delta_layer.startEditing()
        status_idx = self.delta_layer.fields().indexOf("hitl_status")
        proto_idx = self.delta_layer.fields().indexOf("protocolo_oema")

        for feat in targets:
            entry = append_hitl_decision(
                log_path=log_path,
                delta_id=str(feat["delta_id"]),
                cod_imovel=str(feat["cod_imovel"]),
                ref_base_version_id=str(feat["ref_base_version_id"]),
                decision=decision,
                analyst_id=analyst,
                oema_protocol=protocol,
                technical_note=note,
            )
            if status_idx >= 0:
                self.delta_layer.changeAttributeValue(feat.id(), status_idx, decision)
            if proto_idx >= 0 and protocol:
                self.delta_layer.changeAttributeValue(feat.id(), proto_idx, protocol)

        self.delta_layer.commitChanges()
        self.status_label.setText(
            f"Registrado {decision} para {len(targets)} polígono(s) · Hash: {entry.entry_sha256[:12]}…"
        )
