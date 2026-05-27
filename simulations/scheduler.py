import copy

class Simulation:
    def __init__(self):
        self.threads = {}  # tid -> dict of state
        self.thread_order = []
        self.variables = {}
        self.locks = {}       # name -> {'owner': tid, 'queue': []}
        self.semaphores = {}  # name -> {'value': int, 'queue': []}
        self.conditions = {}  # name -> {'queue': []}
        self.trace = []       # list of events
        self.tick = 0
        self.current_thread_index = 0
        self.deadlocked = False
        
    def set_variable(self, name, value):
        self.variables[name] = value
        
    def init_lock(self, name):
        self.locks[name] = {'owner': None, 'queue': []}
        
    def init_semaphore(self, name, value):
        self.semaphores[name] = {'value': value, 'queue': []}
        
    def init_condition(self, name):
        self.conditions[name] = {'queue': []}
        
    def add_thread(self, tid, generator):
        self.threads[tid] = {'gen': generator, 'state': 'READY', 'blocked_on': None}
        self.thread_order.append(tid)
        
    def record_state(self, tid, action, details):
        state_copy = {
            'variables': copy.deepcopy(self.variables),
            'locks': {k: {'owner': v['owner'], 'queue': list(v['queue'])} for k, v in self.locks.items()},
            'semaphores': {k: {'value': v['value'], 'queue': list(v['queue'])} for k, v in self.semaphores.items()},
            'threads': {k: {'state': v['state']} for k, v in self.threads.items()}
        }
        self.trace.append({
            'tick': self.tick,
            'thread': tid,
            'action': action,
            'details': details,
            'state': state_copy
        })
        self.tick += 1

    def run(self, max_ticks=1000):
        while self.tick < max_ticks:
            # Find a ready thread
            start_index = self.current_thread_index
            selected_tid = None
            
            for _ in range(len(self.thread_order)):
                tid = self.thread_order[self.current_thread_index]
                if self.threads[tid]['state'] == 'READY':
                    selected_tid = tid
                    self.current_thread_index = (self.current_thread_index + 1) % len(self.thread_order)
                    break
                self.current_thread_index = (self.current_thread_index + 1) % len(self.thread_order)
                
            if selected_tid is None:
                # No ready threads. Check if all are DONE
                if all(t['state'] == 'DONE' for t in self.threads.values()):
                    break # Finished successfully
                else:
                    self.deadlocked = True
                    self.record_state("SYSTEM", "DEADLOCK", "All remaining threads are blocked.")
                    break
                    
            # Execute one step of the selected thread
            t_info = self.threads[selected_tid]
            try:
                cmd = next(t_info['gen'])
                self._handle_command(selected_tid, cmd)
            except StopIteration:
                t_info['state'] = 'DONE'
                self.record_state(selected_tid, "DONE", "Thread finished execution.")
                
        return self.trace, self.deadlocked

    def _handle_command(self, tid, cmd):
        op = cmd[0]
        t_info = self.threads[tid]
        
        if op == 'ACQUIRE':
            lock_name = cmd[1]
            lock = self.locks[lock_name]
            if lock['owner'] is None:
                lock['owner'] = tid
                self.record_state(tid, "ACQUIRE", f"Acquired lock {lock_name}")
            else:
                t_info['state'] = 'BLOCKED'
                t_info['blocked_on'] = f"lock:{lock_name}"
                lock['queue'].append(tid)
                self.record_state(tid, "BLOCKED", f"Waiting for lock {lock_name}")
                # We do not advance the generator if blocked. The command will be re-attempted or we handle it on release.
                # Actually, when unblocked, the thread will assume it HAS the lock. We shouldn't yield ACQUIRE again.
                # So when it's unblocked, it implicitly gets the lock.
                
        elif op == 'RELEASE':
            lock_name = cmd[1]
            lock = self.locks[lock_name]
            if lock['owner'] == tid:
                lock['owner'] = None
                self.record_state(tid, "RELEASE", f"Released lock {lock_name}")
                if lock['queue']:
                    next_tid = lock['queue'].pop(0)
                    lock['owner'] = next_tid
                    self.threads[next_tid]['state'] = 'READY'
                    self.threads[next_tid]['blocked_on'] = None
                    self.record_state(next_tid, "UNBLOCKED", f"Acquired lock {lock_name}")
            else:
                self.record_state(tid, "ERROR", f"Attempted to release unowned lock {lock_name}")
                
        elif op == 'SEM_WAIT':
            sem_name = cmd[1]
            sem = self.semaphores[sem_name]
            if sem['value'] > 0:
                sem['value'] -= 1
                self.record_state(tid, "SEM_WAIT", f"Decremented semaphore {sem_name} to {sem['value']}")
            else:
                t_info['state'] = 'BLOCKED'
                t_info['blocked_on'] = f"sem:{sem_name}"
                sem['queue'].append(tid)
                self.record_state(tid, "BLOCKED", f"Waiting on semaphore {sem_name}")
                
        elif op == 'SEM_SIGNAL':
            sem_name = cmd[1]
            sem = self.semaphores[sem_name]
            if sem['queue']:
                next_tid = sem['queue'].pop(0)
                self.threads[next_tid]['state'] = 'READY'
                self.threads[next_tid]['blocked_on'] = None
                self.record_state(tid, "SEM_SIGNAL", f"Signaled semaphore {sem_name}, unblocking {next_tid}")
                self.record_state(next_tid, "UNBLOCKED", f"Proceeding after semaphore {sem_name}")
            else:
                sem['value'] += 1
                self.record_state(tid, "SEM_SIGNAL", f"Incremented semaphore {sem_name} to {sem['value']}")
                
        elif op == 'COND_WAIT':
            cond_name = cmd[1]
            lock_name = cmd[2]
            cond = self.conditions[cond_name]
            lock = self.locks[lock_name]
            
            # Release lock
            if lock['owner'] == tid:
                lock['owner'] = None
                if lock['queue']:
                    next_tid = lock['queue'].pop(0)
                    lock['owner'] = next_tid
                    self.threads[next_tid]['state'] = 'READY'
                    self.threads[next_tid]['blocked_on'] = None
                    self.record_state(next_tid, "UNBLOCKED", f"Acquired lock {lock_name}")
            
            t_info['state'] = 'BLOCKED'
            t_info['blocked_on'] = f"cond:{cond_name}"
            # Need to remember which lock to reacquire
            t_info['reacquire_lock'] = lock_name
            cond['queue'].append(tid)
            self.record_state(tid, "COND_WAIT", f"Waiting on condition {cond_name}, released {lock_name}")
            
        elif op == 'COND_SIGNAL':
            cond_name = cmd[1]
            cond = self.conditions[cond_name]
            if cond['queue']:
                next_tid = cond['queue'].pop(0)
                # Thread needs to reacquire the lock.
                lock_name = self.threads[next_tid]['reacquire_lock']
                lock = self.locks[lock_name]
                if lock['owner'] is None:
                    lock['owner'] = next_tid
                    self.threads[next_tid]['state'] = 'READY'
                    self.threads[next_tid]['blocked_on'] = None
                    self.record_state(next_tid, "UNBLOCKED", f"Signaled on {cond_name}, reacquired {lock_name}")
                else:
                    # Move to lock queue
                    self.threads[next_tid]['blocked_on'] = f"lock:{lock_name}"
                    lock['queue'].append(next_tid)
                    self.record_state(next_tid, "MOVED_TO_LOCK", f"Signaled on {cond_name}, waiting for {lock_name}")
            self.record_state(tid, "COND_SIGNAL", f"Signaled condition {cond_name}")
            
        elif op == 'COND_BROADCAST':
            cond_name = cmd[1]
            cond = self.conditions[cond_name]
            self.record_state(tid, "COND_BROADCAST", f"Broadcasting condition {cond_name}")
            while cond['queue']:
                next_tid = cond['queue'].pop(0)
                lock_name = self.threads[next_tid]['reacquire_lock']
                lock = self.locks[lock_name]
                if lock['owner'] is None:
                    lock['owner'] = next_tid
                    self.threads[next_tid]['state'] = 'READY'
                    self.threads[next_tid]['blocked_on'] = None
                    self.record_state(next_tid, "UNBLOCKED", f"Broadcast on {cond_name}, reacquired {lock_name}")
                else:
                    self.threads[next_tid]['blocked_on'] = f"lock:{lock_name}"
                    lock['queue'].append(next_tid)
                    self.record_state(next_tid, "MOVED_TO_LOCK", f"Broadcast on {cond_name}, waiting for {lock_name}")
                    
        elif op == 'READ':
            var_name = cmd[1]
            val = self.variables[var_name]
            self.record_state(tid, "READ", f"Read {var_name} as {val}")
            
        elif op == 'WRITE':
            var_name = cmd[1]
            val = cmd[2]
            self.variables[var_name] = val
            self.record_state(tid, "WRITE", f"Wrote {val} to {var_name}")
            
        elif op == 'LOG':
            msg = cmd[1]
            self.record_state(tid, "LOG", msg)
            
        elif op == 'SET_STATE':
            # E.g., for philosopher state
            var_name = cmd[1]
            idx = cmd[2]
            val = cmd[3]
            if var_name not in self.variables:
                self.variables[var_name] = {}
            if isinstance(self.variables[var_name], list):
                self.variables[var_name][idx] = val
            elif isinstance(self.variables[var_name], dict):
                self.variables[var_name][idx] = val
            self.record_state(tid, "SET_STATE", f"Set {var_name}[{idx}] to {val}")
