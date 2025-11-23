import React from "react";
import "./ChatMessage.css";

function ChatMessage({ msg }) {
  if (msg.sender === "bot-cards") {
    return (
      <div className="card-grid">
        {msg.data.rows.map((row, index) => (
          <div key={index} className="employee-card">
            <div className="profile-circle">
              {row["name"] ? row["name"].charAt(0).toUpperCase() : "?"}
            </div>
            {msg.data.columns.map((col) => (
              <p key={col}>
                <strong>{col}:</strong> {row[col]}
              </p>
            ))}
          </div>
        ))}
      </div>
    );
  }

  return <div className={`message ${msg.sender === "user" ? "user-msg" : "bot-msg"}`}>{msg.text}</div>;
}

export default ChatMessage;
