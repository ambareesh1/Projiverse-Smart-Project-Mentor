"""Sample source files for code intelligence tests."""

SAMPLE_FASTAPI_ROUTES = '''
from fastapi import APIRouter, Depends
from app.services.user_service import UserService

router = APIRouter()

@router.get("/api/users")
def list_users(service: UserService = Depends()):
    return service.list_users()

@router.post("/api/users")
def create_user():
    pass
'''

SAMPLE_EXPRESS_ROUTES = """
const express = require('express');
const app = express();

app.get('/api/items', (req, res) => {
  res.json([]);
});

module.exports = app;
"""

SAMPLE_REACT_COMPONENT = """
import React from 'react';
import axios from 'axios';

export const LoginForm = () => {
  const submit = async () => {
    await axios.post('/api/items', { name: 'demo' });
  };
  return <button onClick={submit}>Login</button>;
};
"""

SAMPLE_DOTNET_CONTROLLER = """
using Microsoft.AspNetCore.Mvc;

[Route("api/[controller]")]
public class ProductsController : ControllerBase
{
    [HttpGet]
    public IActionResult List() => Ok();

    [HttpPost("{id}")]
    public IActionResult Update(int id) => Ok();
}
"""

SAMPLE_SQL_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL
);
"""

SAMPLE_JAVA_CONTROLLER = """
@RestController
@RequestMapping("/api/orders")
public class OrderController {
    @GetMapping("/")
    public List<Order> list() { return List.of(); }
}
"""

SAMPLE_PYTHON_MODEL = """
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
"""
