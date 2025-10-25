#!/usr/bin/env python3
"""
Universal Lab Framework - Interactive Demo UI
Professional interface for Dr. Sarfatti's physics demonstrations.
"""

import sys
import numpy as np
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QSlider, QPushButton, QComboBox, QTextEdit, QTabWidget,
    QGroupBox, QGridLayout, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

# Add current directory to path
sys.path.insert(0, '/home/ubuntu/sarfatti_demo')

from core import SimulationCore, SimulationState
from plugins import FrohlichOscillator, ValentiniEntropy


class SimulationThread(QThread):
    """Background thread for running simulations."""
    
    finished = pyqtSignal(object)  # Emits SimulationResult
    error = pyqtSignal(str)
    
    def __init__(self, sim_core, physics_model, initial_state, t_final, params):
        super().__init__()
        self.sim_core = sim_core
        self.physics_model = physics_model
        self.initial_state = initial_state
        self.t_final = t_final
        self.params = params
    
    def run(self):
        """Run simulation in background."""
        try:
            result = self.sim_core.run_simulation(
                self.physics_model,
                self.initial_state,
                self.t_final,
                self.params
            )
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class PlotCanvas(FigureCanvas):
    """Matplotlib canvas for embedding plots in Qt."""
    
    def __init__(self, parent=None, width=8, height=6, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        super().__init__(self.fig)
        self.setParent(parent)


class SarfattiDemoUI(QMainWindow):
    """Main demo interface for Universal Lab Framework."""
    
    def __init__(self):
        super().__init__()
        
        # Initialize components
        self.sim_core = SimulationCore(dt=1e-3, max_steps=50000)
        self.current_result = None
        self.simulation_thread = None
        
        # Available physics models
        self.physics_models = {
            "Frohlich Oscillator": FrohlichOscillator(),
            "Valentini Entropy": ValentiniEntropy(),
        }
        self.current_model = self.physics_models["Frohlich Oscillator"]
        
        # Initialize UI
        self.init_ui()
        
        # Load initial parameters
        self.load_parameters()
    
    def init_ui(self):
        """Initialize user interface."""
        self.setWindowTitle("Universal Lab Framework - Sarfatti Physics Demo")
        self.setGeometry(100, 100, 1400, 900)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Left panel: Controls
        left_panel = self.create_control_panel()
        main_layout.addWidget(left_panel, stretch=1)
        
        # Right panel: Visualization
        right_panel = self.create_visualization_panel()
        main_layout.addWidget(right_panel, stretch=3)
    
    def create_control_panel(self):
        """Create left control panel."""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)
        
        # Title
        title = QLabel("Universal Lab Framework")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        subtitle = QLabel("Dr. Sarfatti Physics Demo")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)
        
        # Physics model selector
        model_group = QGroupBox("Physics Model")
        model_layout = QVBoxLayout()
        model_group.setLayout(model_layout)
        
        self.model_selector = QComboBox()
        self.model_selector.addItems(list(self.physics_models.keys()))
        self.model_selector.currentTextChanged.connect(self.on_model_changed)
        model_layout.addWidget(self.model_selector)
        
        layout.addWidget(model_group)
        
        # Parameter controls
        self.param_group = QGroupBox("Parameters")
        self.param_layout = QGridLayout()
        self.param_group.setLayout(self.param_layout)
        layout.addWidget(self.param_group)
        
        self.param_sliders = {}
        self.param_labels = {}
        
        # Simulation controls
        sim_group = QGroupBox("Simulation")
        sim_layout = QVBoxLayout()
        sim_group.setLayout(sim_layout)
        
        # Time span control
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("Duration:"))
        self.time_slider = QSlider(Qt.Orientation.Horizontal)
        self.time_slider.setMinimum(1)
        self.time_slider.setMaximum(100)
        self.time_slider.setValue(20)
        self.time_slider.valueChanged.connect(self.on_time_changed)
        time_layout.addWidget(self.time_slider)
        self.time_label = QLabel("20.0 s")
        time_layout.addWidget(self.time_label)
        sim_layout.addLayout(time_layout)
        
        # Run button
        self.run_button = QPushButton("Run Simulation")
        self.run_button.clicked.connect(self.run_simulation)
        self.run_button.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; font-weight: bold; padding: 10px; }")
        sim_layout.addWidget(self.run_button)
        
        layout.addWidget(sim_group)
        
        # Export controls
        export_group = QGroupBox("Export & Verification")
        export_layout = QVBoxLayout()
        export_group.setLayout(export_layout)
        
        export_button = QPushButton("Export Results")
        export_button.clicked.connect(self.export_results)
        export_layout.addWidget(export_button)
        
        verify_button = QPushButton("Show Verification")
        verify_button.clicked.connect(self.show_verification)
        export_layout.addWidget(verify_button)
        
        layout.addWidget(export_group)
        
        # Status display
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setMaximumHeight(150)
        self.status_text.setPlaceholderText("Status messages will appear here...")
        layout.addWidget(QLabel("Status:"))
        layout.addWidget(self.status_text)
        
        layout.addStretch()
        
        return panel
    
    def create_visualization_panel(self):
        """Create right visualization panel."""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)
        
        # Tabs for different views
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Tab 1: Main plots
        self.plot_canvas = PlotCanvas(self, width=10, height=8)
        self.tabs.addTab(self.plot_canvas, "Simulation Results")
        
        # Tab 2: Physics summary
        self.physics_text = QTextEdit()
        self.physics_text.setReadOnly(True)
        self.physics_text.setFont(QFont("Courier", 10))
        self.tabs.addTab(self.physics_text, "Physics Summary")
        
        # Tab 3: Observables
        self.observables_text = QTextEdit()
        self.observables_text.setReadOnly(True)
        self.observables_text.setFont(QFont("Courier", 10))
        self.tabs.addTab(self.observables_text, "Observables")
        
        return panel
    
    def load_parameters(self):
        """Load parameters for current model."""
        # Clear existing parameter controls
        for i in reversed(range(self.param_layout.count())):
            self.param_layout.itemAt(i).widget().setParent(None)
        
        self.param_sliders.clear()
        self.param_labels.clear()
        
        # Get parameters from model
        params = self.current_model.get_default_parameters()
        ranges = self.current_model.get_parameter_ranges()
        descriptions = self.current_model.get_parameter_descriptions()
        
        # Create slider for each parameter
        row = 0
        for param_name, default_value in params.items():
            if param_name not in ranges:
                continue
            
            min_val, max_val = ranges[param_name]
            
            # Label
            label = QLabel(f"{param_name}:")
            self.param_layout.addWidget(label, row, 0)
            
            # Slider
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setMinimum(0)
            slider.setMaximum(1000)
            # Map default value to slider position
            slider_pos = int(1000 * (default_value - min_val) / (max_val - min_val))
            slider.setValue(slider_pos)
            slider.valueChanged.connect(lambda v, name=param_name: self.on_param_changed(name, v))
            self.param_layout.addWidget(slider, row, 1)
            
            # Value label
            value_label = QLabel(f"{default_value:.3f}")
            self.param_layout.addWidget(value_label, row, 2)
            
            self.param_sliders[param_name] = (slider, min_val, max_val)
            self.param_labels[param_name] = value_label
            
            row += 1
        
        # Update physics summary
        self.update_physics_summary()
    
    def get_current_parameters(self):
        """Get current parameter values from sliders."""
        params = {}
        for param_name, (slider, min_val, max_val) in self.param_sliders.items():
            slider_pos = slider.value()
            value = min_val + (slider_pos / 1000.0) * (max_val - min_val)
            params[param_name] = value
        
        # Add parameters that don't have sliders
        default_params = self.current_model.get_default_parameters()
        for key, value in default_params.items():
            if key not in params:
                params[key] = value
        
        return params
    
    def on_model_changed(self, model_name):
        """Handle physics model change."""
        self.current_model = self.physics_models[model_name]
        self.load_parameters()
        self.log_status(f"Switched to {model_name}")
    
    def on_param_changed(self, param_name, slider_value):
        """Handle parameter slider change."""
        slider, min_val, max_val = self.param_sliders[param_name]
        value = min_val + (slider_value / 1000.0) * (max_val - min_val)
        self.param_labels[param_name].setText(f"{value:.3f}")
        self.update_physics_summary()
    
    def on_time_changed(self, value):
        """Handle time slider change."""
        self.time_label.setText(f"{value:.1f} s")
    
    def update_physics_summary(self):
        """Update physics summary text."""
        params = self.get_current_parameters()
        summary = self.current_model.get_physics_summary(params)
        self.physics_text.setPlainText(summary)
    
    def run_simulation(self):
        """Run simulation with current parameters."""
        if self.simulation_thread and self.simulation_thread.isRunning():
            self.log_status("Simulation already running...")
            return
        
        # Get parameters
        params = self.get_current_parameters()
        t_final = self.time_slider.value()
        
        # Validate parameters
        is_valid, msg = self.current_model.validate_parameters(params)
        if not is_valid:
            QMessageBox.warning(self, "Invalid Parameters", msg)
            return
        
        # Initial state
        initial_state = SimulationState(
            self.current_model.get_initial_state(params),
            time=0.0
        )
        
        # Disable run button
        self.run_button.setEnabled(False)
        self.run_button.setText("Running...")
        
        self.log_status(f"Starting simulation: {self.current_model.name}")
        self.log_status(f"  Duration: {t_final:.1f} s")
        self.log_status(f"  Time step: {self.sim_core.dt}")
        
        # Start simulation thread
        self.simulation_thread = SimulationThread(
            self.sim_core,
            self.current_model,
            initial_state,
            t_final,
            params
        )
        self.simulation_thread.finished.connect(self.on_simulation_finished)
        self.simulation_thread.error.connect(self.on_simulation_error)
        self.simulation_thread.start()
    
    def on_simulation_finished(self, result):
        """Handle simulation completion."""
        self.current_result = result
        
        # Re-enable run button
        self.run_button.setEnabled(True)
        self.run_button.setText("Run Simulation")
        
        self.log_status(f"Simulation complete!")
        self.log_status(f"  Steps: {len(result.times)}")
        self.log_status(f"  Hash: {result.result_hash[:16]}...")
        
        # Update plots
        self.update_plots()
        
        # Update observables
        self.update_observables()
    
    def on_simulation_error(self, error_msg):
        """Handle simulation error."""
        self.run_button.setEnabled(True)
        self.run_button.setText("Run Simulation")
        
        self.log_status(f"ERROR: {error_msg}")
        QMessageBox.critical(self, "Simulation Error", error_msg)
    
    def update_plots(self):
        """Update visualization plots."""
        if self.current_result is None:
            return
        
        result = self.current_result
        model_name = self.current_model.name
        
        # Clear figure
        self.plot_canvas.fig.clear()
        
        # Create subplots based on model type
        if isinstance(self.current_model, FrohlichOscillator):
            self.plot_frohlich(result)
        elif isinstance(self.current_model, ValentiniEntropy):
            self.plot_valentini(result)
        
        self.plot_canvas.draw()
    
    def plot_frohlich(self, result):
        """Plot Frohlich oscillator results."""
        times = result.times
        x = result.states[:, 0]
        v = result.states[:, 1]
        
        axes = self.plot_canvas.fig.subplots(2, 2)
        self.plot_canvas.fig.suptitle('Frohlich Oscillator', fontsize=14, fontweight='bold')
        
        # Position
        axes[0, 0].plot(times, x, 'b-', linewidth=1.5)
        axes[0, 0].set_xlabel('Time')
        axes[0, 0].set_ylabel('Position x(t)')
        axes[0, 0].set_title('Oscillator Position')
        axes[0, 0].grid(True, alpha=0.3)
        
        # Phase space
        axes[0, 1].plot(x, v, 'r-', linewidth=1, alpha=0.7)
        axes[0, 1].set_xlabel('Position x')
        axes[0, 1].set_ylabel('Velocity v')
        axes[0, 1].set_title('Phase Space')
        axes[0, 1].grid(True, alpha=0.3)
        
        # Energy
        energy = result.observables['energy']
        axes[1, 0].plot(times, energy, 'g-', linewidth=1.5)
        axes[1, 0].set_xlabel('Time')
        axes[1, 0].set_ylabel('Energy')
        axes[1, 0].set_title('Total Energy')
        axes[1, 0].grid(True, alpha=0.3)
        
        # Condensation
        amplitude = result.observables['amplitude']
        threshold = result.observables['condensation_threshold'][0]
        axes[1, 1].plot(times, amplitude, 'b-', linewidth=1.5, label='Amplitude')
        axes[1, 1].axhline(threshold, color='r', linestyle='--', linewidth=2, 
                          label=f'Threshold f_c = {threshold:.3f}')
        axes[1, 1].set_xlabel('Time')
        axes[1, 1].set_ylabel('Amplitude')
        axes[1, 1].set_title('Frohlich Condensation')
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)
        
        self.plot_canvas.fig.tight_layout()
    
    def plot_valentini(self, result):
        """Plot Valentini entropy results."""
        times = result.times
        entropy = result.observables['entropy']
        decrease = result.observables['entropy_decrease_percent']
        betti_0 = result.observables['betti_0']
        betti_1 = result.observables['betti_1']
        
        axes = self.plot_canvas.fig.subplots(2, 2)
        self.plot_canvas.fig.suptitle('Valentini Post-Quantum Mechanics', fontsize=14, fontweight='bold')
        
        # Entropy
        axes[0, 0].plot(times, entropy, 'b-', linewidth=2)
        axes[0, 0].set_xlabel('Time')
        axes[0, 0].set_ylabel('Entropy H̄(t)')
        axes[0, 0].set_title('Entropy Evolution')
        axes[0, 0].grid(True, alpha=0.3)
        
        # Entropy decrease
        axes[0, 1].plot(times, decrease, 'g-', linewidth=2)
        axes[0, 1].axhline(77.7, color='r', linestyle='--', linewidth=2, label='Validation: 77.7%')
        axes[0, 1].set_xlabel('Time')
        axes[0, 1].set_ylabel('Entropy Decrease (%)')
        axes[0, 1].set_title('Relaxation to Equilibrium')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Betti numbers
        axes[1, 0].plot(times, betti_0, 'b-', linewidth=2, label='β₀ (components)')
        axes[1, 0].plot(times, betti_1, 'r-', linewidth=2, label='β₁ (loops)')
        axes[1, 0].set_xlabel('Time')
        axes[1, 0].set_ylabel('Betti Number')
        axes[1, 0].set_title('Topological Diagnostics')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
        
        # Energy
        energy = result.observables['energy']
        axes[1, 1].plot(times, energy, 'm-', linewidth=2)
        axes[1, 1].set_xlabel('Time')
        axes[1, 1].set_ylabel('Energy')
        axes[1, 1].set_title('Energy Conservation')
        axes[1, 1].grid(True, alpha=0.3)
        
        self.plot_canvas.fig.tight_layout()
    
    def update_observables(self):
        """Update observables text display."""
        if self.current_result is None:
            return
        
        text = "Computed Observables\n"
        text += "=" * 60 + "\n\n"
        
        for key, obs in self.current_result.observables.items():
            text += f"{key}:\n"
            text += f"  Shape: {obs.shape}\n"
            text += f"  Range: [{obs.min():.6e}, {obs.max():.6e}]\n"
            text += f"  Mean: {obs.mean():.6e}\n"
            text += f"  Std: {obs.std():.6e}\n\n"
        
        self.observables_text.setPlainText(text)
    
    def export_results(self):
        """Export simulation results to JSON."""
        if self.current_result is None:
            QMessageBox.warning(self, "No Results", "Run a simulation first")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Results", "", "JSON Files (*.json)"
        )
        
        if filename:
            try:
                manifest_file = self.current_result.export_json(filename)
                self.log_status(f"Exported to {filename}")
                self.log_status(f"Manifest: {manifest_file}")
                QMessageBox.information(self, "Export Successful", 
                                      f"Results exported to:\n{filename}\n\nManifest:\n{manifest_file}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", str(e))
    
    def show_verification(self):
        """Show verification information."""
        if self.current_result is None:
            QMessageBox.warning(self, "No Results", "Run a simulation first")
            return
        
        msg = f"Verification Hash (SHA-256):\n\n{self.current_result.result_hash}\n\n"
        msg += f"Metadata:\n"
        for key, value in self.current_result.metadata.items():
            msg += f"  {key}: {value}\n"
        
        QMessageBox.information(self, "Verification", msg)
    
    def log_status(self, message):
        """Log message to status display."""
        self.status_text.append(message)


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = SarfattiDemoUI()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

