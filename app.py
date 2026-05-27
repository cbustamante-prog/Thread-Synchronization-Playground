from flask import Flask, jsonify, request, render_template
from simulations.mutex import run_mutex_simulation
from simulations.semaphore import run_semaphore_simulation
from simulations.monitor import run_monitor_simulation

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/simulate/mutex', methods=['GET'])
def sim_mutex():
    sync_enabled = request.args.get('sync', 'true').lower() == 'true'
    trace, final_balance = run_mutex_simulation(sync_enabled)
    return jsonify({
        'trace': trace,
        'final_balance': final_balance,
        'deadlock': False
    })

@app.route('/api/simulate/semaphore', methods=['GET'])
def sim_semaphore():
    sync_enabled = request.args.get('sync', 'true').lower() == 'true'
    trace, deadlock = run_semaphore_simulation(sync_enabled)
    return jsonify({
        'trace': trace,
        'deadlock': deadlock
    })

@app.route('/api/simulate/monitor', methods=['GET'])
def sim_monitor():
    sync_enabled = request.args.get('sync', 'true').lower() == 'true'
    trace, deadlock = run_monitor_simulation(sync_enabled)
    return jsonify({
        'trace': trace,
        'deadlock': deadlock
    })

if __name__ == '__main__':
    app.run()
