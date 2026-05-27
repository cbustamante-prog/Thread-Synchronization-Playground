from .scheduler import Simulation

def run_monitor_simulation(sync_enabled=True):
    # sync_enabled=True -> Proper monitor (Dijkstra's Condition Variables)
    # sync_enabled=False -> Naive approach (Deadlock)
    
    sim = Simulation()
    N = 5
    
    # State tracking for UI
    sim.set_variable('state', {i: 'THINKING' for i in range(N)})
    
    if not sync_enabled:
        # Naive: each lock represents a fork
        for i in range(N):
            sim.init_lock(f'fork_{i}')
            
        def naive_philosopher(i):
            left = i
            right = (i + 1) % N
            yield ('SET_STATE', 'state', i, 'HUNGRY')
            
            yield ('LOG', f'P{i} waiting for left fork {left}')
            yield ('ACQUIRE', f'fork_{left}')
            yield ('LOG', f'P{i} acquired left fork {left}')
            
            # Context switch to force deadlock (everyone grabs left)
            yield ('LOG', f'P{i} yields before getting right fork')
            
            yield ('LOG', f'P{i} waiting for right fork {right}')
            yield ('ACQUIRE', f'fork_{right}')
            yield ('LOG', f'P{i} acquired right fork {right}')
            
            yield ('SET_STATE', 'state', i, 'EATING')
            yield ('LOG', f'P{i} is eating')
            
            yield ('RELEASE', f'fork_{left}')
            yield ('RELEASE', f'fork_{right}')
            yield ('SET_STATE', 'state', i, 'THINKING')
            
        for i in range(N):
            sim.add_thread(f'P{i}', naive_philosopher(i))
            
    else:
        # Monitor approach
        sim.init_lock('monitor_lock')
        for i in range(N):
            sim.init_condition(f'cond_{i}')
            
        def test(i):
            left = (i - 1) % N
            right = (i + 1) % N
            state = sim.variables['state']
            if state[i] == 'HUNGRY' and state[left] != 'EATING' and state[right] != 'EATING':
                # Can eat
                yield ('SET_STATE', 'state', i, 'EATING')
                yield ('COND_SIGNAL', f'cond_{i}')
            else:
                yield ('LOG', f'P{i} cannot eat right now.')
                
        def monitor_philosopher(i):
            # take forks
            yield ('ACQUIRE', 'monitor_lock')
            yield ('SET_STATE', 'state', i, 'HUNGRY')
            yield from test(i)
            
            # Check if we got to eat
            while sim.variables['state'][i] != 'EATING':
                yield ('COND_WAIT', f'cond_{i}', 'monitor_lock')
                
            yield ('RELEASE', 'monitor_lock')
            
            # Eat
            yield ('LOG', f'P{i} is eating.')
            
            # put forks
            yield ('ACQUIRE', 'monitor_lock')
            yield ('SET_STATE', 'state', i, 'THINKING')
            left = (i - 1) % N
            right = (i + 1) % N
            yield from test(left)
            yield from test(right)
            yield ('RELEASE', 'monitor_lock')
            
        for i in range(N):
            sim.add_thread(f'P{i}', monitor_philosopher(i))

    trace, deadlock = sim.run()
    return trace, deadlock
