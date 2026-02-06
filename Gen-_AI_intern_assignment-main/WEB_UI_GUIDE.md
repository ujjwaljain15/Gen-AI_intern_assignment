# Web UI Guide

## Starting the Web Interface

```bash
python -m uvicorn main:app --reload
```

Then open your browser and visit: **http://localhost:8000**

## Features

### 🎨 Clean Interface
- Modern, gradient design
- Responsive layout
- Easy to use

### 📝 Task Input
- Large text area for your tasks
- Press Enter to submit (Shift+Enter for new line)
- Clear button to reset

### 💡 Example Tasks
Click on any example to auto-fill:
- "Find the top 5 Python web frameworks on GitHub"
- "What is the weather like in Tokyo?"
- "Find popular machine learning repositories and tell me the weather in San Francisco"
- "Get details about the tensorflow/tensorflow repository"

### 📊 Formatted Output
Results are displayed with:
- ✅ Success/Error indicators
- 📋 Formatted JSON data
- ⚠️ Warnings (if any)
- 📈 Metadata (execution details)

### ⚡ Real-time Processing
- Loading spinner during processing
- Disabled submit button to prevent double-clicks
- Clear error messages

## How to Use

1. **Enter a Task**
   - Type your natural language task in the text area
   - Or click an example task

2. **Process**
   - Click "🚀 Process Task" button
   - Or press Enter

3. **View Results**
   - See formatted output below
   - JSON data is pretty-printed
   - Warnings and metadata included

4. **Try Another**
   - Click "🗑️ Clear" to reset
   - Enter a new task

## Example Workflow

```
1. Visit http://localhost:8000
2. Click: "Find the top 5 Python web frameworks on GitHub"
3. Click: "🚀 Process Task"
4. Wait 3-5 seconds
5. View results with repository data
6. Click "🗑️ Clear"
7. Try another task!
```

## Tips

- **Keyboard Shortcuts**:
  - `Enter` - Submit task
  - `Shift+Enter` - New line in text area

- **Best Practices**:
  - Be specific in your tasks
  - Combine multiple operations (GitHub + Weather)
  - Check warnings for partial results

- **Troubleshooting**:
  - If no response, check console logs
  - Verify API keys in `.env`
  - Check server is running on port 8000

## API Endpoints

While using the web UI, you can also access:

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health
- **Direct API**: POST to http://localhost:8000/api/task

## Customization

The UI is in `static/index.html`. You can customize:
- Colors and styling (CSS section)
- Example tasks
- Layout and design
- JavaScript behavior

---

**Enjoy using the AI Operations Assistant!** 🚀
