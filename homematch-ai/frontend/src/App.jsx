import React from 'react'
import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import Search from './pages/Search'
import PropertyDetail from './pages/PropertyDetail'
import Finance from './pages/Finance'
import Chatbot from './pages/Chatbot'
import Login from './pages/Login'
import Signup from './pages/Signup'

export default function App() {
  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/"              element={<Home />} />
        <Route path="/search"        element={<Search />} />
        <Route path="/property/:id"  element={<PropertyDetail />} />
        <Route path="/finance"       element={<Finance />} />
        <Route path="/chatbot"       element={<Chatbot />} />
        <Route path="/login"         element={<Login />} />
        <Route path="/signup"        element={<Signup />} />
      </Routes>
    </>
  )
}
