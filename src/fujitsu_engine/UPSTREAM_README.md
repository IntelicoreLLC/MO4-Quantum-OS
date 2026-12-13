# Code Structure

## qce_framework/
- `sii_calculator.py` - Sin Information Integral implementation
- `fse_controller.py` - Feedback Saturation Equation
- `percss_engine.py` - PERCSS dimensional reset logic
- `rcd_builder.py` - RCD structure generation

## vqe_implementation/
- `hamiltonian_generator.py` - Molecular Hamiltonian construction
- `vqe_optimizer.py` - Classical optimization loop
- `energy_calculator.py` - Expectation value from measurements
- `convergence_monitor.py` - Convergence criteria checking

## utilities/
- `qasm_converter.py` - Circuit format conversion
- `data_processor.py` - Measurement data handling
- `visualization.py` - Plot generation

## tests/
- Unit tests for all components
- Integration tests
- Validation against known results
