from flask import Flask, render_template, request, jsonify
import sys
import os

# Add the current directory to the path so we can import the simulator
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from run_25q_simulator import run_simulations

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/run', methods=['POST'])
def run_sim():
    try:
        data = request.json
        shots = int(data.get('shots', 10240))
        dt = float(data.get('dt', 0.05))
        steps = int(data.get('steps', 50))
        
        frameworks = data.get('frameworks', ['qiskit', 'cirq'])
        run_qiskit = 'qiskit' in frameworks
        run_cirq = 'cirq' in frameworks
        
        # Run the simulator synchronously
        run_simulations(
            shots=shots, 
            dt_resolution=dt, 
            total_steps=steps, 
            run_qiskit=run_qiskit, 
            run_cirq=run_cirq
        )
        
        return jsonify({
            "status": "success",
            "message": "Simulation completed successfully! Check the generated CSV and JSON files."
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

if __name__ == '__main__':
    print("Starting MO4 Control Panel on http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
