import React from 'react'
import { Link, useNavigate } from 'react-router-dom'

export default function Navbar() {
  const navigate = useNavigate()
  const name = localStorage.getItem('userName')

  function logout() {
    localStorage.clear()
    navigate('/login')
  }

  return (
    <nav className="navbar">
      <Link to="/" className="navbar-brand">🏠 HomeMatch AI</Link>
      <div className="navbar-links">
        <Link to="/search">Search</Link>
        <Link to="/finance">Finance</Link>
        <Link to="/chatbot">Assistant</Link>
        {name ? (
          <>
            <span className="navbar-user">Hi, {name}</span>
            <button className="btn btn-outline" onClick={logout}>Logout</button>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/signup" className="btn btn-primary">Sign Up</Link>
          </>
        )}
      </div>
    </nav>
  )
}
