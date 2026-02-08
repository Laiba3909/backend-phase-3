# @specs/features/ai-chatbot.md
# @specs/features/task-crud.md
"""
MCP (Model Context Protocol) tools for task operations.
These tools are exposed to AI agents for database operations.
"""

from datetime import datetime, date
from typing import List, Optional
from uuid import UUID

from sqlmodel import Session, select

from backend.models import Task, TaskCreate, TaskUpdate


def add_task(
    session: Session,
    user_id: UUID,
    title: str,
    description: Optional[str] = None,
    due_date: Optional[date] = None
) -> Task:
    """
    MCP tool: Add a new task for a user.
    
    Args:
        session: Database session
        user_id: User ID
        title: Task title
        description: Optional task description
        due_date: Optional due date
    
    Returns:
        Created task
    """
    task = Task(
        user_id=user_id,
        title=title,
        description=description,
        due_date=due_date,
        status="pending"
    )
    
    session.add(task)
    session.commit()
    session.refresh(task)
    
    return task


def list_tasks(
    session: Session,
    user_id: UUID,
    status: Optional[str] = None,
    limit: int = 100
) -> List[Task]:
    """
    MCP tool: List tasks for a user with optional filtering.
    
    Args:
        session: Database session
        user_id: User ID
        status: Optional status filter ('pending' or 'completed')
        limit: Maximum number of tasks to return
    
    Returns:
        List of tasks
    """
    statement = select(Task).where(Task.user_id == user_id)
    
    if status:
        statement = statement.where(Task.status == status)
    
    statement = statement.order_by(Task.created_at.desc()).limit(limit)
    tasks = session.exec(statement).all()
    
    return tasks


def update_task(
    session: Session,
    user_id: UUID,
    task_id: UUID,
    updates: TaskUpdate
) -> Task:
    """
    MCP tool: Update an existing task.
    
    Args:
        session: Database session
        user_id: User ID
        task_id: Task ID to update
        updates: TaskUpdate object with fields to update
    
    Returns:
        Updated task
    
    Raises:
        ValueError: If task not found or user not authorized
    """
    task = session.get(Task, task_id)
    
    if not task:
        raise ValueError(f"Task with ID {task_id} not found")
    
    if task.user_id != user_id:
        raise ValueError(f"User not authorized to update task {task_id}")
    
    # Update fields
    update_data = updates.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(task, key, value)
    
    # If marking as completed, set completed_at
    if update_data.get("status") == "completed" and not task.completed_at:
        task.completed_at = datetime.utcnow()
    elif update_data.get("status") == "pending":
        task.completed_at = None
    
    task.updated_at = datetime.utcnow()
    
    session.add(task)
    session.commit()
    session.refresh(task)
    
    return task


def delete_task(
    session: Session,
    user_id: UUID,
    task_id: UUID
) -> bool:
    """
    MCP tool: Delete a task.
    
    Args:
        session: Database session
        user_id: User ID
        task_id: Task ID to delete
    
    Returns:
        True if deleted, False otherwise
    
    Raises:
        ValueError: If user not authorized
    """
    task = session.get(Task, task_id)
    
    if not task:
        return False
    
    if task.user_id != user_id:
        raise ValueError(f"User not authorized to delete task {task_id}")
    
    session.delete(task)
    session.commit()
    
    return True


def complete_task(
    session: Session,
    user_id: UUID,
    task_id: UUID,
    complete: bool = True
) -> Task:
    """
    MCP tool: Mark a task as complete or incomplete.
    
    Args:
        session: Database session
        user_id: User ID
        task_id: Task ID
        complete: True to mark as complete, False to mark as pending
    
    Returns:
        Updated task
    
    Raises:
        ValueError: If task not found or user not authorized
    """
    task = session.get(Task, task_id)
    
    if not task:
        raise ValueError(f"Task with ID {task_id} not found")
    
    if task.user_id != user_id:
        raise ValueError(f"User not authorized to update task {task_id}")
    
    if complete:
        task.status = "completed"
        if not task.completed_at:
            task.completed_at = datetime.utcnow()
    else:
        task.status = "pending"
        task.completed_at = None
    
    task.updated_at = datetime.utcnow()
    
    session.add(task)
    session.commit()
    session.refresh(task)
    
    return task


def get_task(
    session: Session,
    user_id: UUID,
    task_id: UUID
) -> Optional[Task]:
    """
    MCP tool: Get a specific task by ID.
    
    Args:
        session: Database session
        user_id: User ID
        task_id: Task ID
    
    Returns:
        Task if found and authorized, None otherwise
    """
    task = session.get(Task, task_id)
    
    if not task:
        return None
    
    if task.user_id != user_id:
        return None
    
    return task


def search_tasks(
    session: Session,
    user_id: UUID,
    query: str,
    limit: int = 20
) -> List[Task]:
    """
    MCP tool: Search tasks by title or description.
    
    Args:
        session: Database session
        user_id: User ID
        query: Search query
        limit: Maximum number of results
    
    Returns:
        List of matching tasks
    """
    statement = select(Task).where(
        Task.user_id == user_id,
        (Task.title.ilike(f"%{query}%")) | (Task.description.ilike(f"%{query}%"))
    ).limit(limit)
    
    tasks = session.exec(statement).all()
    return tasks