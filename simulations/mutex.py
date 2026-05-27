from .scheduler import Simulation

def run_mutex_simulation(sync_enabled=True):
    sim = Simulation()
    sim.set_variable('balance', 0)
    if sync_enabled:
        sim.init_lock('balance_lock')
        
    def thread_func(tid):
        yield ('LOG', f'{tid} starting deposit.')
        if sync_enabled:
            yield ('ACQUIRE', 'balance_lock')
            
        yield ('READ', 'balance')
        local_balance = sim.variables['balance']
        yield ('LOG', f'{tid} read balance: {local_balance}')
        
        # Simulate some work / context switch time
        yield ('LOG', f'{tid} calculating new balance...')
        
        new_balance = local_balance + 100
        yield ('WRITE', 'balance', new_balance)
        yield ('LOG', f'{tid} wrote new balance: {new_balance}')
        
        if sync_enabled:
            yield ('RELEASE', 'balance_lock')
            
        yield ('LOG', f'{tid} finished deposit.')

    sim.add_thread('T1', thread_func('T1'))
    sim.add_thread('T2', thread_func('T2'))
    
    trace, deadlock = sim.run()
    return trace, sim.variables['balance']
