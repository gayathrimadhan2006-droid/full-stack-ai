const chat = document.getElementById("chat");
const form = document.getElementById("chatForm");
const input = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const clearBtn = document.getElementById("clearBtn");
const statusText = document.getElementById("status");

let history = [];

function addMessage(role, content) {
    const wrapper = document.createElement("div");
    wrapper.className = `message ${role}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = content;

    wrapper.appendChild(bubble);
    chat.appendChild(wrapper);
    chat.scrollTop = chat.scrollHeight;
}

function setLoading(loading) {
    sendBtn.disabled = loading;
    input.disabled = loading;
    sendBtn.textContent = loading ? "Thinking..." : "Send";
    statusText.textContent = loading ? "Generating a response..." : "";
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const message = input.value.trim();
    if (!message) return;

    addMessage("user", message);
    history.push({ role: "user", content: message });
    input.value = "";
    setLoading(true);

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message,
                history
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Request failed.");
        }

        addMessage("assistant", data.answer);
        history.push({ role: "assistant", content: data.answer });
    } catch (error) {
        addMessage(
            "assistant",
            `Sorry, something went wrong.\n\n${error.message}`
        );
    } finally {
        setLoading(false);
        input.focus();
    }
});

clearBtn.addEventListener("click", () => {
    history = [];
    chat.innerHTML = `
        <div class="message assistant">
            <div class="bubble">
                Hello! I am ChatFlow AI. What would you like to know?
            </div>
        </div>
    `;
    statusText.textContent = "";
    input.focus();
});

input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        form.requestSubmit();
    }
});
