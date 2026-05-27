document.addEventListener('DOMContentLoaded', () => {
    // UI Elements
    const tabs = document.querySelectorAll('.tab-btn');
    const syncToggle = document.getElementById('sync-toggle');
    const syncLabel = document.getElementById('sync-label');
    const btnGenerate = document.getElementById('btn-generate');
    const btnPlay = document.getElementById('btn-play');
    const btnPause = document.getElementById('btn-pause');
    const btnPrev = document.getElementById('btn-prev');
    const btnStep = document.getElementById('btn-step');
    const btnReset = document.getElementById('btn-reset');
    const playbackControls = document.getElementById('playback-controls');
    const speedSlider = document.getElementById('speed-slider');
    const tickDisplay = document.getElementById('tick-display');
    const totalTicksDisplay = document.getElementById('total-ticks');
    const logContainer = document.getElementById('log-container');
    const stateContainer = document.getElementById('state-container');
    const visContainer = document.getElementById('vis-container');
    const statusBanner = document.getElementById('status-banner');

    // State
    let currentTab = 'mutex';
    let simulationData = null;
    let currentTick = 0;
    let playbackInterval = null;

    // --- Initialization & Event Listeners ---

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            currentTab = tab.dataset.target;
            resetUI();
        });
    });

    syncToggle.addEventListener('change', (e) => {
        if (e.target.checked) {
            syncLabel.textContent = "Synchronization ON (Safe)";
            syncLabel.style.color = "var(--success-color)";
        } else {
            syncLabel.textContent = "Synchronization OFF (Unsafe/Deadlock)";
            syncLabel.style.color = "var(--danger-color)";
        }
        resetUI(); // Force regeneration
    });

    btnGenerate.addEventListener('click', generateSimulation);
    
    btnPlay.addEventListener('click', playSimulation);
    btnPause.addEventListener('click', pauseSimulation);
    btnPrev.addEventListener('click', prevSimulation);
    btnStep.addEventListener('click', stepSimulation);
    btnReset.addEventListener('click', resetPlayback);

    speedSlider.addEventListener('input', () => {
        if (playbackInterval) {
            pauseSimulation();
            playSimulation();
        }
    });

    // --- Core Logic ---

    function resetUI() {
        pauseSimulation();
        simulationData = null;
        currentTick = 0;
        playbackControls.classList.add('disabled');
        logContainer.innerHTML = '';
        stateContainer.innerHTML = '';
        visContainer.innerHTML = '<div class="placeholder">Click "Generate Simulation" to start.</div>';
        statusBanner.className = 'status-banner hidden';
        tickDisplay.textContent = '0';
        totalTicksDisplay.textContent = '0';
    }

    async function generateSimulation() {
        resetUI();
        btnGenerate.disabled = true;
        btnGenerate.textContent = "Generating...";
        
        const isSyncOn = syncToggle.checked;
        
        try {
            const response = await fetch(`/api/simulate/${currentTab}?sync=${isSyncOn}`);
            const data = await response.json();
            
            simulationData = data;
            
            // Setup UI for playback
            playbackControls.classList.remove('disabled');
            totalTicksDisplay.textContent = simulationData.trace.length - 1; // 0-indexed ticks
            
            // Render Initial Logs (hidden/inactive)
            renderLogs(simulationData.trace);
            
            // Initial render
            renderTick(0);
            
        } catch (error) {
            console.error("Failed to generate simulation:", error);
            showStatus("Error generating simulation. Check console.", "error");
        } finally {
            btnGenerate.disabled = false;
            btnGenerate.textContent = "Generate Simulation";
        }
    }

    function showStatus(message, type) {
        statusBanner.textContent = message;
        statusBanner.className = `status-banner status-${type}`;
    }

    // --- Playback Controls ---

    function getDelay() {
        const speed = speedSlider.value; // 1 to 10
        // Map 1 to 1000ms (slow), 10 to 100ms (fast)
        return 1100 - (speed * 100);
    }

    function playSimulation() {
        if (!simulationData) return;
        if (currentTick >= simulationData.trace.length - 1) {
             if (currentTick > 0) resetPlayback();
        }
        
        btnPlay.style.display = 'none';
        btnPause.style.display = 'inline-block';
        
        playbackInterval = setInterval(() => {
            if (currentTick < simulationData.trace.length - 1) {
                stepSimulation();
            } else {
                pauseSimulation();
            }
        }, getDelay());
    }

    function pauseSimulation() {
        clearInterval(playbackInterval);
        playbackInterval = null;
        btnPlay.style.display = 'inline-block';
        btnPause.style.display = 'none';
    }

    function prevSimulation() {
        if (!simulationData || currentTick <= 0) return;
        currentTick--;
        renderTick(currentTick);
    }

    function stepSimulation() {
        if (!simulationData || currentTick >= simulationData.trace.length - 1) return;
        currentTick++;
        renderTick(currentTick);
    }

    function resetPlayback() {
        pauseSimulation();
        currentTick = 0;
        renderTick(0);
        // Scroll logs to top
        logContainer.scrollTop = 0;
    }

    // --- Rendering ---

    function renderLogs(trace) {
        logContainer.innerHTML = '';
        trace.forEach((event, idx) => {
            const div = document.createElement('div');
            div.className = `log-entry`;
            div.id = `log-idx-${idx}`;
            
            const timeSpan = document.createElement('span');
            timeSpan.textContent = `[${event.tick}] `;
            timeSpan.style.color = '#7f8c8d';
            
            const threadSpan = document.createElement('span');
            threadSpan.textContent = `${event.thread}: `;
            threadSpan.className = `log-thread-${event.thread}`;
            
            const actionSpan = document.createElement('span');
            actionSpan.textContent = event.action;
            actionSpan.className = `log-action-${event.action}`;
            actionSpan.style.marginRight = '8px';
            
            const detailSpan = document.createElement('span');
            detailSpan.textContent = event.details;
            
            div.appendChild(timeSpan);
            if(event.thread !== "SYSTEM") div.appendChild(threadSpan);
            div.appendChild(actionSpan);
            div.appendChild(detailSpan);
            
            logContainer.appendChild(div);
        });
    }

    function renderTick(tickIndex) {
        if (!simulationData || !simulationData.trace[tickIndex]) return;
        
        tickDisplay.textContent = tickIndex;
        const event = simulationData.trace[tickIndex];
        const state = event.state;
        
        // Highlight active log, mark past/future steps
        document.querySelectorAll('.log-entry').forEach((el, idx) => {
            el.classList.remove('active', 'past');
            if (idx < tickIndex) {
                el.classList.add('past');
                el.style.display = 'block';
            } else if (idx === tickIndex) {
                el.classList.add('active');
                el.style.display = 'block';
            } else {
                el.style.display = 'none';
            }
        });
        
        const activeLog = document.getElementById(`log-idx-${tickIndex}`);
        if (activeLog) {
            // Auto-scroll logic to center the active log
            const containerHeight = logContainer.clientHeight;
            const logOffset = activeLog.offsetTop;
            const logHeight = activeLog.clientHeight;
            // Center the log entry in the middle of the container
            logContainer.scrollTop = logOffset - (containerHeight / 2) + (logHeight / 2);
        }
        
        // Check for deadlock/end state at this tick
        statusBanner.className = 'status-banner hidden';
        if (event.action === "DEADLOCK" || simulationData.deadlock && tickIndex === simulationData.trace.length - 1) {
            showStatus("DEADLOCK DETECTED! Threads are stuck.", "error");
        } else if (tickIndex === simulationData.trace.length - 1 && currentTab === 'mutex') {
            const expected = 200; // Hardcoded expected for 2 threads depositing 100
            const actual = state.variables.balance;
            if (actual !== expected) {
                showStatus(`RACE CONDITION! Final balance is ${actual} (Expected ${expected}). Lost Update occurred.`, "error");
            } else {
                showStatus(`Success! Final balance is correct: ${actual}.`, "success");
            }
        } else if (tickIndex === simulationData.trace.length - 1) {
             showStatus("Simulation finished successfully without deadlock.", "success");
        }

        // Render State Variables Text
        renderStateGrid(state);

        // Render Visualization
        if (currentTab === 'mutex') renderMutexVis(state, event);
        else if (currentTab === 'semaphore') renderSemaphoreVis(state, event);
        else if (currentTab === 'monitor') renderMonitorVis(state, event);
    }

    function renderStateGrid(state) {
        let html = '';
        
        // Variables
        for (const [k, v] of Object.entries(state.variables)) {
            let displayVal = typeof v === 'object' ? JSON.stringify(v) : v;
            html += `<div class="state-item"><strong>VAR ${k}:</strong> ${displayVal}</div>`;
        }
        
        // Locks
        for (const [k, v] of Object.entries(state.locks)) {
             html += `<div class="state-item"><strong>LOCK ${k}:</strong> Owner=${v.owner || 'None'}, Queue=[${v.queue.join(',')}]</div>`;
        }
        
        // Semaphores
        for (const [k, v] of Object.entries(state.semaphores)) {
             html += `<div class="state-item"><strong>SEM ${k}:</strong> Val=${v.value}, Queue=[${v.queue.join(',')}]</div>`;
        }
        
        stateContainer.innerHTML = html;
    }

    // --- Specific Visualizations ---

    function renderMutexVis(state, event) {
        const balance = state.variables.balance || 0;
        const lockOwner = state.locks.balance_lock ? state.locks.balance_lock.owner : null;
        
        let html = `
            <div class="bank-vis">
                <h3>Bank Account</h3>
                <div class="bank-balance">$${balance}</div>
                <div style="margin-bottom:1rem;">Lock Owner: ${lockOwner || 'None'}</div>
                <div class="threads-container">
        `;
        
        ['T1', 'T2'].forEach(tid => {
            const threadState = state.threads[tid] ? state.threads[tid].state : 'UNKNOWN';
            const isActive = event.thread === tid;
            const hasLock = lockOwner === tid;
            
            html += `
                <div class="thread-box ${isActive ? 'active' : ''}">
                    <h4>${tid}</h4>
                    <p>State: <strong>${threadState}</strong></p>
                    <p>${hasLock ? '🔐 Has Lock' : '🔓 No Lock'}</p>
                </div>
            `;
        });
        
        html += `</div></div>`;
        visContainer.innerHTML = html;
    }
    
    function renderSemaphoreVis(state, event) {
        let html = `<div class="sem-vis">`;
        
        ['A', 'B'].forEach(semName => {
            const sem = state.semaphores[semName];
            if(!sem) return;
            
            // If value is 0 and someone holds it, we must infer owner by who took it, 
            // but our simulation doesn't track strict ownership for semaphores. 
            // We can just show available units and queue.
            
            html += `
                <div class="resource-box">
                    <div class="resource-icon">📦</div>
                    <div style="flex-grow:1;">
                        <h4 style="margin:0;">Resource ${semName}</h4>
                        <div style="font-size:0.9rem; color:#7f8c8d;">Available Units: <strong>${sem.value}</strong></div>
                    </div>
                    <div>
                        <div style="font-size:0.8rem; margin-bottom:4px;">Waiting Queue:</div>
                        ${sem.queue.length === 0 ? '<em>Empty</em>' : sem.queue.map(t => `<span class="owner-tag">${t}</span>`).join(' ')}
                    </div>
                </div>
            `;
        });
        
        html += `<div class="threads-container" style="margin-top:2rem;">`;
        ['T1', 'T2'].forEach(tid => {
            const threadState = state.threads[tid] ? state.threads[tid].state : 'UNKNOWN';
            const isActive = event.thread === tid;
            
            html += `
                <div class="thread-box ${isActive ? 'active' : ''}">
                    <h4>${tid}</h4>
                    <p>State: <strong>${threadState}</strong></p>
                </div>
            `;
        });
        html += `</div></div>`;
        visContainer.innerHTML = html;
    }

    function renderMonitorVis(state, event) {
        const N = 5;
        const philStates = state.variables.state || {};
        
        let html = `
            <div class="monitor-container">
                <div class="table-vis">
                    <div class="table"></div>
        `;
        
        // Calculate positions in a circle
        const radius = 100;
        const centerX = 150;
        const centerY = 150;
        
        for (let i = 0; i < N; i++) {
            const angle = (i * (360 / N) - 90) * (Math.PI / 180);
            const x = centerX + radius * Math.cos(angle);
            const y = centerY + radius * Math.sin(angle);
            
            const pState = philStates[i] || 'THINKING';
            
            html += `
                <div class="philosopher ${pState}" style="left:${x}px; top:${y}px;" title="P${i} is ${pState}">
                    P${i}
                </div>
            `;
            
            // Fork logic (simplified visual: draw between philosophers)
            const forkAngle = ((i + 0.5) * (360 / N) - 90) * (Math.PI / 180);
            const fx = centerX + (radius * 0.6) * Math.cos(forkAngle);
            const fy = centerY + (radius * 0.6) * Math.sin(forkAngle);
            const rot = (i + 0.5) * (360 / N);
            
            // Check fork ownership
            let isOwned = false;
            let owner = null;
            let ownerColor = 'silver';
            
            if (state.locks[`fork_${i}`] && state.locks[`fork_${i}`].owner) {
                // Naive approach (locks exist)
                isOwned = true;
                owner = state.locks[`fork_${i}`].owner;
            } else {
                // Monitor approach (check who is eating)
                // Fork i is used by philosopher i (left) and (i - 1 + N) % N (right)
                const leftPhil = i;
                const rightPhil = (i - 1 + N) % N;
                if (philStates[leftPhil] === 'EATING') {
                    isOwned = true;
                    owner = `P${leftPhil}`;
                } else if (philStates[rightPhil] === 'EATING') {
                    isOwned = true;
                    owner = `P${rightPhil}`;
                }
            }
            
            if (isOwned && owner) {
                if (owner === 'P0') ownerColor = '#3498db';
                else if (owner === 'P1') ownerColor = '#e74c3c';
                else if (owner === 'P2') ownerColor = '#2ecc71';
                else if (owner === 'P3') ownerColor = '#f1c40f';
                else if (owner === 'P4') ownerColor = '#9b59b6';
            }
            
            html += `
                <div class="fork" style="left:${fx}px; top:${fy}px; transform: translate(-50%, -50%) rotate(${rot}deg); background:${ownerColor};" title="Fork ${i} is ${isOwned ? 'held by ' + owner : 'free'}"></div>
            `;
        }
        
        html += `
                </div>
                <div class="legend-container">
                    <div class="legend-group">
                        <h4>Philosopher States:</h4>
                        <div class="legend-item"><span class="legend-color state-thinking"></span> Thinking</div>
                        <div class="legend-item"><span class="legend-color state-hungry"></span> Hungry</div>
                        <div class="legend-item"><span class="legend-color state-eating"></span> Eating</div>
                    </div>
                    <div class="legend-group" style="margin-top: 0.5rem;">
                        <h4>Fork Owners:</h4>
                        <div class="legend-item"><span class="legend-color p0-color"></span> P0</div>
                        <div class="legend-item"><span class="legend-color p1-color"></span> P1</div>
                        <div class="legend-item"><span class="legend-color p2-color"></span> P2</div>
                        <div class="legend-item"><span class="legend-color p3-color"></span> P3</div>
                        <div class="legend-item"><span class="legend-color p4-color"></span> P4</div>
                        <div class="legend-item"><span class="legend-color unowned-color"></span> Unowned</div>
                    </div>
                </div>
            </div>
        `;
        visContainer.innerHTML = html;
    }
});
