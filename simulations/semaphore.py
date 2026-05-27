from .scheduler import Simulation

def run_semaphore_simulation(sync_enabled=True):
    # sync_enabled=True means we do NOT deadlock (acquire in same order)
    # sync_enabled=False means we intentionally deadlock (acquire in opposite order)
    
    sim = Simulation()
    sim.init_semaphore('A', 1)
    sim.init_semaphore('B', 1)
    
    def thread_1():
        yield ('LOG', 'T1 starting.')
        yield ('LOG', 'T1 waiting on A...')
        yield ('SEM_WAIT', 'A')
        yield ('LOG', 'T1 acquired A.')
        
        yield ('LOG', 'T1 doing work with A...')
        
        yield ('LOG', 'T1 waiting on B...')
        yield ('SEM_WAIT', 'B')
        yield ('LOG', 'T1 acquired B.')
        
        yield ('LOG', 'T1 doing work with A and B...')
        
        yield ('SEM_SIGNAL', 'B')
        yield ('LOG', 'T1 released B.')
        
        yield ('SEM_SIGNAL', 'A')
        yield ('LOG', 'T1 released A.')

    def thread_2_safe():
        yield ('LOG', 'T2 starting.')
        yield ('LOG', 'T2 waiting on A...')
        yield ('SEM_WAIT', 'A')
        yield ('LOG', 'T2 acquired A.')
        
        yield ('LOG', 'T2 doing work with A...')
        
        yield ('LOG', 'T2 waiting on B...')
        yield ('SEM_WAIT', 'B')
        yield ('LOG', 'T2 acquired B.')
        
        yield ('LOG', 'T2 doing work with A and B...')
        
        yield ('SEM_SIGNAL', 'B')
        yield ('LOG', 'T2 released B.')
        
        yield ('SEM_SIGNAL', 'A')
        yield ('LOG', 'T2 released A.')

    def thread_2_deadlock():
        yield ('LOG', 'T2 starting.')
        yield ('LOG', 'T2 waiting on B...')
        yield ('SEM_WAIT', 'B')
        yield ('LOG', 'T2 acquired B.')
        
        yield ('LOG', 'T2 doing work with B...')
        
        yield ('LOG', 'T2 waiting on A...')
        yield ('SEM_WAIT', 'A')
        yield ('LOG', 'T2 acquired A.')
        
        yield ('LOG', 'T2 doing work with A and B...')
        
        yield ('SEM_SIGNAL', 'A')
        yield ('LOG', 'T2 released A.')
        
        yield ('SEM_SIGNAL', 'B')
        yield ('LOG', 'T2 released B.')

    def thread_3_starvation():
        # High priority thread that constantly acquires A and releases it
        yield ('LOG', 'T3 (High Priority) starting.')
        for _ in range(5):
            yield ('LOG', 'T3 waiting on A...')
            yield ('SEM_WAIT', 'A')
            yield ('LOG', 'T3 doing quick work with A...')
            yield ('SEM_SIGNAL', 'A')

    sim.add_thread('T1', thread_1())
    if sync_enabled:
        # Safe version
        sim.add_thread('T2', thread_2_safe())
    else:
        # Unsafe version
        sim.add_thread('T2', thread_2_deadlock())
        
    # We always run T3 to show it competing for A, but if safe, T1 and T2 still get a chance eventually (not true starvation)
    # Actually, let's only add T3 in unsafe mode to emphasize starvation of T1
    if not sync_enabled:
         sim.add_thread('T3', thread_3_starvation())
        
    trace, deadlock = sim.run()
    return trace, deadlock
