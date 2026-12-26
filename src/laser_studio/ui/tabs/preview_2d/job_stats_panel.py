"""Statistics of the generated job: lines, average power, estimated time."""

from PyQt6.QtWidgets import QGroupBox, QLabel, QVBoxLayout

from laser_studio.i18n import tr


class JobStatsPanel(QGroupBox):
    """Number of lines, average power and estimated time of the job.

    Simple display, on the right of the 2D preview: the window passes it the texts at each generation or import
    of G-Code:

        panel = JobStatsPanel()
        panel.set_stats("Lignes : 4", "Puissance : 12 %", "Temps : 1 min")
    """

    def __init__(self, parent=None):
        super().__init__(tr("ui.job_stats_box"), parent)
        self.lines_label = QLabel(tr("ui.job_lines"))
        self.power_label = QLabel(tr("ui.job_avg_power"))
        self.time_label = QLabel(tr("ui.job_estimated_time"))
        layout = QVBoxLayout(self)
        layout.addWidget(self.lines_label)
        layout.addWidget(self.power_label)
        layout.addWidget(self.time_label)

    def set_stats(self, lines, power, time):
        """Texts of the job statistics: lines, power, time.

        Args:
            lines: text of the number of lines.
            power: text of the average power.
            time: text of the estimated duration.
        """
        self.lines_label.setText(lines)
        self.power_label.setText(power)
        self.time_label.setText(time)
