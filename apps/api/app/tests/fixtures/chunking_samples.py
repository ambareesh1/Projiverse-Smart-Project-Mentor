"""Sample source files for chunking tests."""

PYTHON_FASTAPI = '''\
from fastapi import APIRouter

router = APIRouter()


@router.get("/items")
def list_items():
    """Return all items."""
    return []


@router.post("/items")
def create_item(name: str):
    return {"name": name}


class ItemService:
    def get_all(self):
        return []
'''

REACT_COMPONENT = '''\
import React from "react";

export function ItemList({ items }) {
  return (
    <ul>
      {items.map((item) => (
        <li key={item.id}>{item.name}</li>
      ))}
    </ul>
  );
}

export default ItemList;
'''

EXPRESS_ROUTES = '''\
const express = require("express");
const router = express.Router();

router.get("/api/users", (req, res) => {
  res.json([]);
});

router.post("/api/users", (req, res) => {
  res.status(201).json(req.body);
});

module.exports = router;
'''

DOTNET_CONTROLLER = '''\
using Microsoft.AspNetCore.Mvc;

namespace MyApp.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ItemsController : ControllerBase
{
    [HttpGet]
    public IActionResult GetAll()
    {
        return Ok();
    }

    [HttpPost]
    public IActionResult Create([FromBody] ItemDto dto)
    {
        return Created("", dto);
    }
}
'''

SQL_SCHEMA = '''\
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    total DECIMAL(10, 2) NOT NULL
);
'''

PLAIN_TEXT_FALLBACK = """\
line one
line two
line three
line four
line five
line six
line seven
line eight
line nine
line ten
"""
