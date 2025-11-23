// import React, { useState } from "react";
// import ChatMessage from "./components/ChatMessage.jsx";
// import "./ChatBox.css";

// function App() {
//   const [messages, setMessages] = useState([]);
//   const [input, setInput] = useState("");
//   const [loading, setLoading] = useState(false);

//   const sendMessage = async () => {
//     if (!input.trim()) return;

//     const userMessage = { sender: "user", text: input };
//     setMessages((prev) => [...prev, userMessage]);
//     setLoading(true);

//     try {
//       const response = await fetch("http://localhost:8000/api/chat", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ question: input }),
//       });

//       const data = await response.json();
//       setLoading(false);

//       if (data.type === "text") {
//         setMessages((prev) => [...prev, { sender: "bot", text: data.answer }]);
//       } else if (data.type === "table") {
//         setMessages((prev) => [...prev, { sender: "bot-cards", data }]);
//       }
//     } catch (error) {
//       setLoading(false);
//       setMessages((prev) => [
//         ...prev,
//         { sender: "bot", text: "⚠ Error connecting to backend." },
//       ]);
//     }

//     setInput("");
//   };

//   return (
//     <div className="chat-container">
//       <h2 className="title">RMG Skills Chatbot</h2>

//       <div className="chat-box">
//         {messages.map((msg, i) => (
//           <ChatMessage key={i} msg={msg} />
//         ))}
//         {loading && <div className="loading">Thinking...</div>}
//       </div>

//       <div className="input-area">
//         <input
//           type="text"
//           placeholder="Ask something like: Who is on bench?"
//           value={input}
//           onChange={(e) => setInput(e.target.value)}
//           onKeyDown={(e) => e.key === "Enter" && sendMessage()}
//         />
//         <button onClick={sendMessage}>Send</button>
//       </div>
//     </div>
//   );
// }

// export default App;
import React, { useState, useRef, useEffect } from "react";
import ChatMessage from "./components/ChatMessage.jsx";
import "./ChatBox.css";

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const chatBoxRef = useRef(null);

  // Auto-scroll when messages change
  useEffect(() => {
    if (chatBoxRef.current) {
      chatBoxRef.current.scrollTop = chatBoxRef.current.scrollHeight;
    }
  }, [messages, loading]);

  const sendMessage = async () => {
    if (!input.trim()) return;
    const userMessage = { sender: "user", text: input };
    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: input }),
      });

      const data = await response.json();
      setLoading(false);

      if (data.type === "text") {
        setMessages((prev) => [...prev, { sender: "bot", text: data.answer }]);
      } else if (data.type === "cards") {
        setMessages((prev) => [...prev, { sender: "bot-cards", data }]);
      }
    } catch (error) {
      setLoading(false);
      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: "⚠ Error connecting to backend." },
      ]);
    }
    setInput("");
  };

  return (
    <div className="chat-container">
      <h2 className="title">Chatbot</h2>

      <div className="chat-box" ref={chatBoxRef}>
        {messages.map((msg, i) => (
          <ChatMessage key={i} msg={msg} />
        ))}
        {loading && <div className="loading">Thinking...</div>}
      </div>

      <div className="input-area">
        <input
          type="text"
          placeholder="Ask something like: Who is on bench?"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
        />
        <button onClick={sendMessage}>Send</button>
      </div>
    </div>
  );
}

export default App;
