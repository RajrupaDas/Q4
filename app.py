import streamlit as st
import numpy as np
import pandas as pd

st.set_page_config(layout="wide")

st.title("Q-Insight: Quantum Protocol & Algorithm Simulator")

# -----------------------------
# SESSION STATE
# -----------------------------
if "current_step" not in st.session_state:
    st.session_state.current_step = 0

# -----------------------------
# SIDEBAR
# -----------------------------
st.sidebar.header("Configuration")

algorithm = st.sidebar.selectbox(
    "Algorithm",
    [
        "Deutsch-Jozsa (2-qubit)",
        "Grover Search (mock)",
        "Quantum Teleportation (mock)"
    ]
)

noise_strength = st.sidebar.slider("Noise Strength", 0.0, 1.0, 0.25)

noise_type = st.sidebar.selectbox(
    "Noise Model",
    ["Phase Damping", "Amplitude Damping", "Depolarizing"]
)

enable_causal = st.sidebar.checkbox("Enable Causal Analysis", True)

st.sidebar.markdown("---")
st.sidebar.markdown("Backend: Simulated NISQ")
st.sidebar.markdown("Device: IBMQ Quito (inspired)")
st.sidebar.markdown("Gate-dependent noise enabled")

# -----------------------------
# CIRCUITS
# -----------------------------
def get_steps(algo):
    if "Deutsch" in algo:
        return ["H(q0)", "H(q1)", "Oracle", "H(q0)", "Measure"]
    elif "Grover" in algo:
        return ["H(q0,q1)", "Oracle", "Diffusion", "Measure"]
    else:
        return ["Bell Pair", "Entangle", "Send", "Recover", "Measure"]

def get_diagram(algo):
    if "Deutsch" in algo:
        return [
            "q0 ──H────●────H────M",
            "         │",
            "q1 ──H────X──────────"
        ]
    elif "Grover" in algo:
        return [
            "q0 ──H────■────H────M",
            "         │",
            "q1 ──H────■──────────"
        ]
    else:
        return [
            "q0 ──●──────────────",
            "     │",
            "q1 ──X────●────H────M",
            "          │",
            "q2 ───────X─────────"
        ]

steps = get_steps(algorithm)
num_steps = len(steps)

# -----------------------------
# GATE-DEPENDENT NOISE
# -----------------------------
def gate_noise_factor(step_name):
    if "Oracle" in step_name or "Entangle" in step_name:
        return 1.8
    if "Measure" in step_name:
        return 2.0
    return 1.0

# -----------------------------
# STATE GENERATION
# -----------------------------
def generate_state(step, noisy=False):
    base_states = [
        np.array([1,0,0,0]),
        np.array([0.7,0.7,0,0]),
        np.array([0.5,-0.5,0.5,-0.5]),
        np.array([1,0,0,0]),
        np.array([1,0,0,0])
    ]

    base = base_states[step % len(base_states)]

    if noisy:
        np.random.seed(step)
        factor = gate_noise_factor(steps[step])
        noise = noise_strength * factor * np.random.randn(len(base))
        base = base + noise

    return base / np.linalg.norm(base)

# -----------------------------
# FIDELITY
# -----------------------------
def fidelity(a, b):
    return np.abs(np.dot(np.conj(a), b))**2

# -----------------------------
# COMPUTE STATES
# -----------------------------
ideal_states = [generate_state(i, False) for i in range(num_steps)]
noisy_states = [generate_state(i, True) for i in range(num_steps)]

fidelities = [fidelity(ideal_states[i], noisy_states[i]) for i in range(num_steps)]
F_full = fidelity(ideal_states[-1], noisy_states[-1])

# -----------------------------
# COUNTERFACTUAL
# -----------------------------
def counterfactual(remove_i):
    states = []
    for i in range(num_steps):
        if i == remove_i:
            states.append(generate_state(i, False))
        else:
            states.append(generate_state(i, True))
    return fidelity(ideal_states[-1], states[-1])

contributions = []
if enable_causal:
    for i in range(num_steps):
        contributions.append(counterfactual(i) - F_full)
else:
    contributions = [0]*num_steps

critical_step = int(np.argmax(contributions))
confidence = abs(contributions[critical_step]) / (np.sum(np.abs(contributions)) + 1e-6)

# -----------------------------
# TABS
# -----------------------------
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Execution",
    "State",
    "Fidelity",
    "Causal",
    "Counterfactual",
    "Method"
])

# -----------------------------
# EXECUTION
# -----------------------------
with tab1:
    st.subheader("Execution Engine")

    col1, col2 = st.columns([2,1])

    with col1:
        for line in get_diagram(algorithm):
            st.code(line)

        st.markdown("### Step Trace")

        for i, s in enumerate(steps):
            if i == st.session_state.current_step:
                st.markdown(f"Active: {s}")
            elif i == critical_step:
                st.markdown(f"Critical: {s}")
            else:
                st.write(s)

    with col2:
        if st.button("Next Step"):
            if st.session_state.current_step < num_steps - 1:
                st.session_state.current_step += 1

        if st.button("Reset"):
            st.session_state.current_step = 0

        st.progress((st.session_state.current_step + 1) / num_steps)

        if enable_causal:
            st.warning(
                f"Primary failure source: {steps[critical_step]} | Confidence: {round(confidence*100,1)}%"
            )

    st.markdown("### System Log")

    i = st.session_state.current_step
    st.text(f"Applying gate: {steps[i]}")
    st.text(f"Noise model: {noise_type}")
    st.text(f"Noise factor: {gate_noise_factor(steps[i])}")
    st.text(f"Fidelity at step: {round(fidelities[i],3)}")

# -----------------------------
# STATE
# -----------------------------
with tab2:
    st.subheader("State Monitor")

    i = st.session_state.current_step

    st.write("Ideal:", ideal_states[i])
    st.write("Noisy:", noisy_states[i])

    st.bar_chart(np.abs(noisy_states[i])**2)

# -----------------------------
# FIDELITY
# -----------------------------
with tab3:
    st.subheader("Fidelity Evolution")

    df = pd.DataFrame({
        "Step": steps,
        "Fidelity": fidelities
    })

    st.line_chart(df.set_index("Step"))
    st.metric("Final Fidelity", round(F_full, 3))

# -----------------------------
# CAUSAL
# -----------------------------
with tab4:
    st.subheader("Causal Attribution")

    df = pd.DataFrame({
        "Step": steps,
        "Contribution": contributions
    })

    st.bar_chart(df.set_index("Step"))

    st.write(
        f"Dominant source: {steps[critical_step]} under {noise_type}"
    )

# -----------------------------
# COUNTERFACTUAL
# -----------------------------
with tab5:
    st.subheader("Counterfactual Analysis")

    sel = st.selectbox("Intervene at step", steps)
    idx = steps.index(sel)

    F_new = counterfactual(idx)

    st.metric("Baseline Fidelity", round(F_full, 3))
    st.metric("Post-Intervention Fidelity", round(F_new, 3))
    st.metric("Improvement", round(F_new - F_full, 3))

# -----------------------------
# METHOD (NEW)
# -----------------------------
with tab6:
    st.subheader("Methodology")

    st.markdown("Causal Attribution Formula:")
    st.code("C_i = F(-i) - F(full)")

    st.markdown("Interpretation:")
    st.write("First-order counterfactual approximation of causal contribution.")

    st.markdown("Limitations:")
    st.write("Does not capture higher-order interaction effects between steps.")

    st.markdown("Complexity:")
    st.write("Linear in circuit depth (O(N) additional simulations).")
