"use client";

import React, { useState, useEffect, useRef } from "react";
import { 
  Database, 
  Upload, 
  Trash2, 
  MessageSquare, 
  Plus, 
  ChevronRight, 
  ChevronDown, 
  Terminal, 
  BarChart3, 
  FileSpreadsheet, 
  Send, 
  Loader2, 
  RefreshCw,
  Sparkles,
  Info,
  Calendar,
  Layers,
  ArrowRight
} from "lucide-react";
import * as api from "../services/api";

export default function Home() {
  // Files states
  const [files, setFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState(null);
  const fileInputRef = useRef(null);

  // Sessions states
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);

  // Input states
  const [inputMessage, setInputMessage] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  // UI states
  const [expandedSqlId, setExpandedSqlId] = useState(null);
  const [showSchemaId, setShowSchemaId] = useState(null);
  const messagesEndRef = useRef(null);

  // 1. Initial Load: Fetch Files & Sessions
  useEffect(() => {
    fetchFiles();
    fetchSessions();
  }, []);

  // Scroll to bottom of chat when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const fetchFiles = async () => {
    try {
      const data = await api.listFiles();
      setFiles(data);
    } catch (err) {
      console.error("Error fetching files:", err);
    }
  };

  const fetchSessions = async () => {
    try {
      const data = await api.listSessions();
      setSessions(data);
    } catch (err) {
      console.error("Error fetching sessions:", err);
    }
  };

  // 2. Handle File Upload
  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setIsUploading(true);
    setUploadError(null);

    try {
      const uploaded = await api.uploadFile(file);
      setFiles((prev) => [uploaded, ...prev]);
      setSelectedFile(uploaded);
      // Start a session automatically for the uploaded file
      handleCreateSession(uploaded.id);
    } catch (err) {
      setUploadError(err.message || "Failed to upload dataset.");
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  // 3. Handle Delete File
  const handleDeleteFile = async (e, fileId) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this dataset? All associated chats will be deleted.")) return;

    try {
      await api.deleteFile(fileId);
      setFiles((prev) => prev.filter((f) => f.id !== fileId));
      if (selectedFile?.id === fileId) {
        setSelectedFile(null);
        setActiveSession(null);
        setMessages([]);
      }
      fetchSessions();
    } catch (err) {
      alert("Failed to delete dataset: " + err.message);
    }
  };

  // 4. Handle Create Session
  const handleCreateSession = async (fileId) => {
    try {
      const session = await api.createSession(fileId);
      setSessions((prev) => [session, ...prev]);
      setActiveSession(session);
      setMessages([]);
      
      // Auto-populate introductory greeting
      setMessages([
        {
          id: 0,
          role: "assistant",
          content: `Hi there! I've loaded your dataset. I've examined the schema and am ready to write DuckDB SQL queries to analyze it. Feel free to ask questions like "Summarize the column distributions" or ask for a specific chart!`,
          created_at: new Date().toISOString()
        }
      ]);
    } catch (err) {
      setErrorMsg("Failed to start session: " + err.message);
    }
  };

  // 5. Select Session
  const handleSelectSession = async (session) => {
    setActiveSession(session);
    const file = files.find((f) => f.id === session.file_id);
    if (file) setSelectedFile(file);

    setIsLoadingMessages(true);
    setErrorMsg(null);
    try {
      const history = await api.getSessionMessages(session.id);
      setMessages(history.length > 0 ? history : [
        {
          id: 0,
          role: "assistant",
          content: `Hi there! I've loaded your dataset. I've examined the schema and am ready to write DuckDB SQL queries to analyze it. Feel free to ask questions like "Summarize the column distributions" or ask for a specific chart!`,
          created_at: new Date().toISOString()
        }
      ]);
    } catch (err) {
      setErrorMsg("Failed to load message history: " + err.message);
    } finally {
      setIsLoadingMessages(false);
    }
  };

  // 6. Delete Session
  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this chat history?")) return;

    try {
      await api.deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSession?.id === sessionId) {
        setActiveSession(null);
        setMessages([]);
      }
    } catch (err) {
      alert("Failed to delete session: " + err.message);
    }
  };

  // 7. Send Message
  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!inputMessage.trim() || !activeSession || isSending) return;

    const userText = inputMessage;
    setInputMessage("");
    setErrorMsg(null);
    isSending;

    // Add user message locally
    const tempUserMsg = {
      id: Date.now(),
      role: "user",
      content: userText,
      created_at: new Date().toISOString()
    };
    setMessages((prev) => [...prev, tempUserMsg]);
    setIsSending(true);

    try {
      const response = await api.sendMessage(activeSession.id, userText);
      setMessages((prev) => [...prev, response]);
    } catch (err) {
      setErrorMsg(err.message || "Something went wrong.");
      // Keep user's input so they don't lose it
      setInputMessage(userText);
    } finally {
      setIsSending(false);
    }
  };

  // Get schema dictionary for rendering
  const getFileSchema = (file) => {
    if (!file?.schema_json) return {};
    try {
      return JSON.parse(file.schema_json);
    } catch (e) {
      return {};
    }
  };

  const getActiveSessionFileName = () => {
    if (!activeSession) return "";
    const file = files.find((f) => f.id === activeSession.file_id);
    return file ? file.filename : "Unknown File";
  };

  return (
    <div className="flex h-screen bg-slate-950 text-slate-100 overflow-hidden font-sans">
      
      {/* SIDEBAR PANEL */}
      <aside className="w-80 border-r border-slate-800 bg-slate-900/60 backdrop-blur-md flex flex-col flex-shrink-0">
        
        {/* LOGO */}
        <div className="p-5 border-b border-slate-800 flex items-center gap-3">
          <div className="p-2 bg-indigo-600/30 border border-indigo-500/50 rounded-lg text-indigo-400">
            <Sparkles className="h-6 w-6 animate-pulse" />
          </div>
          <div>
            <h1 className="font-bold text-lg leading-tight bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
              Autonomous
            </h1>
            <span className="text-xs text-slate-400 tracking-wider uppercase font-semibold">Data Agent</span>
          </div>
        </div>

        {/* UPLOAD FILE CONTAINER */}
        <div className="p-4 border-b border-slate-800">
          <div 
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-xl p-4 text-center cursor-pointer transition-all duration-300 ${
              isUploading 
                ? "border-indigo-500/50 bg-indigo-950/20" 
                : "border-slate-700 hover:border-indigo-500/50 hover:bg-slate-800/40"
            }`}
          >
            <input 
              type="file"
              ref={fileInputRef}
              onChange={handleFileUpload}
              className="hidden"
              accept=".csv,.json,.db,.sqlite,.sqlite3,.txt"
            />
            {isUploading ? (
              <div className="flex flex-col items-center gap-2 text-indigo-400">
                <Loader2 className="h-8 w-8 animate-spin" />
                <span className="text-sm font-medium">Processing Schema...</span>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-1.5 text-slate-300">
                <Upload className="h-6 w-6 text-indigo-400" />
                <span className="text-sm font-semibold">Upload Dataset</span>
                <span className="text-xs text-slate-500">CSV, JSON, SQLite, TXT</span>
              </div>
            )}
          </div>
          {uploadError && (
            <p className="mt-2 text-xs text-rose-400 bg-rose-950/30 border border-rose-900/50 p-2 rounded-lg">
              {uploadError}
            </p>
          )}
        </div>

        {/* DATASETS SECTION */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
          
          <div>
            <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center justify-between">
              <span>Your Datasets</span>
              <span className="bg-slate-800 text-slate-400 px-1.5 py-0.5 rounded text-[10px]">
                {files.length}
              </span>
            </h3>
            {files.length === 0 ? (
              <p className="text-xs text-slate-600 italic p-2">No datasets uploaded yet.</p>
            ) : (
              <div className="space-y-1.5 max-h-48 overflow-y-auto custom-scrollbar pr-1.5">
                {files.map((file) => (
                  <div 
                    key={file.id}
                    onClick={() => {
                      setSelectedFile(file);
                      // Start a new session for this file or select existing session if there's one
                      const fileSession = sessions.find((s) => s.file_id === file.id);
                      if (fileSession) {
                        handleSelectSession(fileSession);
                      } else {
                        handleCreateSession(file.id);
                      }
                    }}
                    className={`group w-full text-left p-3 rounded-lg border text-sm transition-all duration-200 cursor-pointer flex items-center justify-between ${
                      selectedFile?.id === file.id 
                        ? "bg-slate-800/80 border-slate-700 shadow-md shadow-black/20" 
                        : "bg-slate-900/30 border-transparent hover:bg-slate-800/30"
                    }`}
                  >
                    <div className="flex items-center gap-2.5 overflow-hidden">
                      <FileSpreadsheet className="h-4.5 w-4.5 text-indigo-400 flex-shrink-0" />
                      <div className="truncate">
                        <p className="font-medium text-slate-200 truncate">{file.filename}</p>
                        <p className="text-[11px] text-slate-500">
                          {(file.file_size / 1024).toFixed(1)} KB • {Object.keys(getFileSchema(file)).length} columns
                        </p>
                      </div>
                    </div>
                    <button 
                      onClick={(e) => handleDeleteFile(e, file.id)}
                      className="opacity-0 group-hover:opacity-100 hover:text-rose-400 text-slate-500 p-1 rounded transition-all"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* SESSIONS SECTION */}
          <div>
            <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center justify-between">
              <span>Chat Sessions</span>
              <span className="bg-slate-800 text-slate-400 px-1.5 py-0.5 rounded text-[10px]">
                {sessions.length}
              </span>
            </h3>
            {sessions.length === 0 ? (
              <p className="text-xs text-slate-600 italic p-2">No active chats.</p>
            ) : (
              <div className="space-y-1 max-h-48 overflow-y-auto custom-scrollbar pr-1.5">
                {sessions.map((session) => {
                  const isActive = activeSession?.id === session.id;
                  const sessionFile = files.find((f) => f.id === session.file_id);
                  return (
                    <div
                      key={session.id}
                      onClick={() => handleSelectSession(session)}
                      className={`group flex items-center justify-between p-2.5 rounded-md text-xs cursor-pointer transition-all duration-150 ${
                        isActive 
                          ? "bg-indigo-950/40 text-indigo-300 border border-indigo-900/50" 
                          : "hover:bg-slate-800/30 text-slate-400 border border-transparent"
                      }`}
                    >
                      <div className="flex items-center gap-2 overflow-hidden">
                        <MessageSquare className="h-3.5 w-3.5 flex-shrink-0 text-indigo-500" />
                        <span className="truncate font-medium">
                          {sessionFile ? sessionFile.filename : `Chat ${session.id.slice(0, 5)}`}
                        </span>
                      </div>
                      <button
                        onClick={(e) => handleDeleteSession(e, session.id)}
                        className="opacity-0 group-hover:opacity-100 p-0.5 hover:text-rose-400 rounded"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

        </div>

        {/* FOOTER */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/50 flex items-center gap-2 justify-center text-xs text-slate-500">
          <Database className="h-3.5 w-3.5" />
          <span>Local Engine: DuckDB + SQLite</span>
        </div>

      </aside>

      {/* MAIN CONTAINER */}
      <main className="flex-1 flex flex-col bg-slate-900 overflow-hidden relative">
        
        {activeSession ? (
          <>
            {/* SESSION HEADER */}
            <header className="h-16 border-b border-slate-800 bg-slate-900/80 backdrop-blur-md px-6 flex items-center justify-between flex-shrink-0 z-10">
              <div className="flex items-center gap-3">
                <div className="p-1.5 bg-indigo-500/10 border border-indigo-500/20 rounded-md text-indigo-400">
                  <Database className="h-4.5 w-4.5" />
                </div>
                <div>
                  <h2 className="font-semibold text-sm text-slate-200">
                    Querying: <span className="text-indigo-400">{getActiveSessionFileName()}</span>
                  </h2>
                  <p className="text-[11px] text-slate-500">
                    Agent session active: ID {activeSession.id.slice(0,8)}
                  </p>
                </div>
              </div>

              {/* SCHEMA TOGGLE */}
              {selectedFile && (
                <div className="relative">
                  <button 
                    onClick={() => setShowSchemaId(showSchemaId === selectedFile.id ? null : selectedFile.id)}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-800/40 text-xs text-slate-300 hover:bg-slate-800 hover:border-slate-600 transition-all font-medium"
                  >
                    <Info className="h-3.5 w-3.5 text-indigo-400" />
                    <span>Schema Metadata</span>
                    <ChevronDown className={`h-3.5 w-3.5 transition-transform duration-200 ${showSchemaId === selectedFile.id ? "rotate-180" : ""}`} />
                  </button>

                  {showSchemaId === selectedFile.id && (
                    <div className="absolute right-0 mt-2 w-80 bg-slate-900 border border-slate-700 rounded-xl shadow-xl p-4 z-50 animate-in fade-in slide-in-from-top-2 duration-200">
                      <h4 className="text-xs font-bold text-indigo-400 mb-2 border-b border-slate-800 pb-1.5 flex items-center gap-1">
                        <Layers className="h-3.5 w-3.5" />
                        <span>Column Details ({Object.keys(getFileSchema(selectedFile)).length})</span>
                      </h4>
                      <div className="max-h-60 overflow-y-auto space-y-1.5 custom-scrollbar text-xs">
                        {Object.entries(getFileSchema(selectedFile)).map(([col, dtype]) => (
                          <div key={col} className="flex justify-between border-b border-slate-800/50 pb-1">
                            <span className="font-mono text-slate-300 font-semibold">{col}</span>
                            <span className="text-indigo-400/90 font-mono bg-indigo-950/40 px-1 rounded border border-indigo-900/30 text-[10px]">{dtype}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </header>

            {/* MESSAGES DISPLAY */}
            <div className="flex-1 overflow-y-auto p-6 space-y-6 custom-scrollbar bg-slate-950/20">
              
              {messages.map((msg, index) => {
                const isUser = msg.role === "user";
                return (
                  <div key={msg.id || index} className={`flex ${isUser ? "justify-end" : "justify-start"} items-start gap-3`}>
                    
                    {/* Bot Icon */}
                    {!isUser && (
                      <div className="p-2 bg-indigo-600/20 border border-indigo-500/30 rounded-lg text-indigo-400 flex-shrink-0 mt-1">
                        <Sparkles className="h-4 w-4" />
                      </div>
                    )}

                    <div className={`max-w-[85%] space-y-3`}>
                      
                      {/* Text content bubble */}
                      <div 
                        className={`p-4 rounded-2xl shadow-sm border ${
                          isUser 
                            ? "bg-gradient-to-br from-indigo-600 to-indigo-700 border-indigo-500/40 text-slate-100 rounded-tr-none" 
                            : "bg-slate-900/90 border-slate-800/90 text-slate-200 rounded-tl-none"
                        }`}
                      >
                        <p className="text-sm leading-relaxed whitespace-pre-wrap">{msg.content}</p>
                      </div>

                      {/* SQL Query toggle */}
                      {msg.sql_query && (
                        <div className="bg-slate-900/70 border border-slate-800 rounded-xl overflow-hidden shadow-inner">
                          <button
                            onClick={() => setExpandedSqlId(expandedSqlId === msg.id ? null : msg.id)}
                            className="w-full flex items-center justify-between p-3 text-xs font-mono font-medium text-indigo-300 hover:bg-slate-800/40 transition-all border-b border-slate-800/40"
                          >
                            <span className="flex items-center gap-2">
                              <Terminal className="h-3.5 w-3.5 text-indigo-400" />
                              <span>View Generated SQL</span>
                            </span>
                            <ChevronRight className={`h-4 w-4 transition-transform duration-200 ${expandedSqlId === msg.id ? "rotate-90" : ""}`} />
                          </button>

                          {expandedSqlId === msg.id && (
                            <div className="p-3 bg-slate-950/80 font-mono text-xs text-indigo-200 overflow-x-auto whitespace-pre border-t border-slate-900">
                              <code>{msg.sql_query}</code>
                            </div>
                          )}
                        </div>
                      )}

                      {/* Generated base64 Chart rendering */}
                      {msg.chart_base64 && (
                        <div className="border border-slate-800 rounded-2xl overflow-hidden bg-slate-900/40 p-4 flex flex-col items-center gap-3 shadow-md max-w-2xl">
                          <div className="w-full flex items-center justify-between border-b border-slate-800 pb-2 mb-1">
                            <span className="text-xs font-semibold text-slate-400 flex items-center gap-1.5">
                              <BarChart3 className="h-4.5 w-4.5 text-indigo-400" />
                              <span>Visualization Output</span>
                            </span>
                          </div>
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img 
                            src={msg.chart_base64} 
                            alt="Generated Visualization" 
                            className="rounded-xl shadow-lg border border-slate-800 max-h-96 w-full object-contain"
                          />
                        </div>
                      )}

                      {/* Table result rendering */}
                      {msg.query_result && msg.query_result.length > 0 && (
                        <div className="border border-slate-800 rounded-2xl overflow-hidden bg-slate-900/30 shadow-md">
                          <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/60 p-3">
                            <span className="text-xs font-semibold text-slate-400 flex items-center gap-1.5">
                              <Database className="h-4 w-4 text-indigo-400" />
                              <span>Query Results ({msg.query_result.length} rows)</span>
                            </span>
                          </div>

                          <div className="overflow-x-auto max-h-80 custom-scrollbar">
                            <table className="w-full text-left border-collapse text-xs">
                              <thead>
                                <tr className="border-b border-slate-800 bg-slate-950/40 text-slate-400 font-mono">
                                  {Object.keys(msg.query_result[0]).map((col) => (
                                    <th key={col} className="p-3 font-semibold">{col}</th>
                                  ))}
                                </tr>
                              </thead>
                              <tbody>
                                {msg.query_result.map((row, idx) => (
                                  <tr 
                                    key={idx} 
                                    className={`border-b border-slate-800/40 hover:bg-slate-800/20 transition-all ${
                                      idx % 2 === 0 ? "bg-slate-900/10" : "bg-transparent"
                                    }`}
                                  >
                                    {Object.values(row).map((val, cellIdx) => (
                                      <td key={cellIdx} className="p-3 text-slate-300 font-mono">
                                        {val !== null ? String(val) : <span className="text-slate-600 italic">null</span>}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}

                    </div>
                  </div>
                );
              })}

              {/* Bot typing state */}
              {isSending && (
                <div className="flex justify-start items-start gap-3">
                  <div className="p-2 bg-indigo-600/20 border border-indigo-500/30 rounded-lg text-indigo-400 flex-shrink-0 mt-1">
                    <Loader2 className="h-4 w-4 animate-spin" />
                  </div>
                  <div className="p-4 bg-slate-900/90 border border-slate-800 rounded-2xl rounded-tl-none flex items-center gap-2">
                    <span className="text-xs text-slate-400 font-medium">Agent executing query...</span>
                  </div>
                </div>
              )}

              {errorMsg && (
                <div className="bg-rose-950/30 border border-rose-900/50 p-4 rounded-xl text-sm text-rose-300 flex items-start gap-3">
                  <div className="p-1 bg-rose-500/10 rounded-md text-rose-400 mt-0.5">
                    <Info className="h-4 w-4" />
                  </div>
                  <div>
                    <h5 className="font-semibold text-slate-200">Execution Error</h5>
                    <p className="text-xs mt-1 text-rose-400">{errorMsg}</p>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* CHAT INPUT BAR */}
            <div className="p-4 border-t border-slate-800 bg-slate-900/50 flex-shrink-0">
              <form onSubmit={handleSendMessage} className="max-w-4xl mx-auto flex items-center gap-2 bg-slate-950 border border-slate-800 rounded-xl p-1.5 focus-within:border-indigo-500/50 focus-within:shadow-md focus-within:shadow-indigo-500/5 transition-all">
                <input
                  type="text"
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  placeholder="Ask a question (e.g. 'Show product sales by region as a bar chart')"
                  className="flex-1 bg-transparent px-3 py-2 text-sm focus:outline-none placeholder-slate-500 text-slate-200"
                  disabled={isSending}
                />
                <button
                  type="submit"
                  disabled={!inputMessage.trim() || isSending}
                  className="bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg p-2.5 disabled:opacity-50 disabled:hover:bg-indigo-600 transition-all"
                >
                  <Send className="h-4.5 w-4.5" />
                </button>
              </form>
            </div>
          </>
        ) : (
          /* EMPTY STATE PANEL */
          <div className="flex-1 flex flex-col items-center justify-center p-8 text-center relative overflow-hidden bg-[radial-gradient(ellipse_at_center,rgba(55,48,163,0.08),transparent)]">
            
            {/* Grid Overlay */}
            <div className="absolute inset-0 bg-[linear-gradient(to_right,#0f172a_1px,transparent_1px),linear-gradient(to_bottom,#0f172a_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_50%,#000_70%,transparent_100%)] opacity-30"></div>
            
            <div className="max-w-xl z-10 space-y-6">
              
              {/* Logo/Icon badge */}
              <div className="inline-flex p-3 bg-gradient-to-br from-indigo-500/20 to-purple-500/20 border border-indigo-500/30 rounded-2xl text-indigo-400 shadow-xl shadow-indigo-500/5 mx-auto">
                <Sparkles className="h-10 w-10 animate-pulse" />
              </div>

              <div className="space-y-2">
                <h2 className="text-3xl font-extrabold tracking-tight bg-gradient-to-r from-indigo-300 via-purple-300 to-pink-300 bg-clip-text text-transparent">
                  Autonomous Data Analyst
                </h2>
                <p className="text-slate-400 text-sm max-w-md mx-auto">
                  An AI agent capable of writing, executing, and visualizing DuckDB SQL queries against your raw dataset in real-time.
                </p>
              </div>

              {/* Action Buttons */}
              <div className="bg-slate-900/80 border border-slate-800 p-6 rounded-2xl shadow-xl flex flex-col gap-4 text-left">
                <h3 className="text-sm font-semibold text-slate-300 flex items-center gap-2 border-b border-slate-800 pb-2">
                  <Database className="h-4.5 w-4.5 text-indigo-400" />
                  <span>Getting Started</span>
                </h3>
                
                <div className="space-y-3.5 text-xs text-slate-400">
                  <div className="flex items-start gap-3">
                    <span className="bg-indigo-950 text-indigo-400 px-2 py-0.5 rounded font-mono font-bold mt-0.5">1</span>
                    <div>
                      <p className="font-semibold text-slate-300">Upload a Dataset</p>
                      <p className="mt-0.5">Drag & drop or click the upload box in the left sidebar to ingest a CSV, JSON, SQLite, or raw TXT file.</p>
                    </div>
                  </div>
                  
                  <div className="flex items-start gap-3">
                    <span className="bg-indigo-950 text-indigo-400 px-2 py-0.5 rounded font-mono font-bold mt-0.5">2</span>
                    <div>
                      <p className="font-semibold text-slate-300">Start the Session</p>
                      <p className="mt-0.5">The app registers your file schema and boots a secure session linked to the Gemini LLM agent.</p>
                    </div>
                  </div>

                  <div className="flex items-start gap-3">
                    <span className="bg-indigo-950 text-indigo-400 px-2 py-0.5 rounded font-mono font-bold mt-0.5">3</span>
                    <div>
                      <p className="font-semibold text-slate-300">Analyze with Natural Language</p>
                      <p className="mt-0.5">Ask questions, request summaries, filter records, or request bar charts, line plots, and pie charts dynamically.</p>
                    </div>
                  </div>
                </div>

                <button 
                  onClick={() => fileInputRef.current?.click()}
                  className="w-full mt-2 bg-gradient-to-r from-indigo-600 to-indigo-700 hover:from-indigo-500 hover:to-indigo-600 text-white font-medium py-2.5 px-4 rounded-xl transition-all shadow-lg shadow-indigo-600/15 flex items-center justify-center gap-2 text-xs"
                >
                  <Upload className="h-4 w-4" />
                  <span>Choose File to Upload</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>

            </div>
          </div>
        )}

      </main>

      {/* CUSTOM GLOBAL STYLING */}
      <style jsx global>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 8px;
          height: 8px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: rgba(15, 23, 42, 0.6);
          border-radius: 99px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: rgba(99, 102, 241, 0.45);
          border-radius: 99px;
          border: 1px solid rgba(15, 23, 42, 0.4);
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: rgba(99, 102, 241, 0.85);
        }
      `}</style>
    </div>
  );
}
