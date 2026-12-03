# Project Setup and Execution Guide

## Prerequisites

Make sure you have the following installed:

- Python
- [uv](https://docs.astral.sh/uv/)
- Streamlit
- Required project dependencies

## 1. Install Dependencies

Navigate to the project directory and install the dependencies:

```bash
uv sync
```

## 2. Run the Authentication Server

First, start the authentication server by running `auth.py`.

```bash
uv run uvicorn auth:app --reload --port 8000
```

The authentication server will run on:

`http://localhost:8000`

**Note:** Keep this terminal running while starting the main application.

## 3. Run the Main FastAPI Application

Open a new terminal in the project directory and start the main application.

```bash
uv run uvicorn main:app --reload --port 8001
```

The main API will run on:

`http://localhost:8001`

**Important:**
- The authentication server uses port `8000`.
- The main application must use a different port, such as `8001`, `8002`, or another available port.
- Do not use the same port for both servers.

## 4. Run Test Cases

To execute individual test files, use the following commands:

**Run main application tests:**

```bash
uv run pytest test_main.py -v
```

**Run authentication tests:**

```bash
uv run pytest test_auth.py -v
```

To run all test cases:

```bash
uv run pytest -v
```

The `-v` flag enables verbose output, displaying individual test results.

## 5. Run the Streamlit UI

Once the backend services are running, open another terminal and execute:

```bash
uv run streamlit run app.py
```

The Streamlit interface will open in your browser, usually at:

`http://localhost:8501`

## Execution Order

Follow this order when starting the complete project:

1. **Authentication Server:** Run `auth.py` on port `8000`.
2. **Main API:** Run `main.py` on port `8001` (or another available port).
3. **Testing:** Execute `test_main.py` and `test_auth.py` using pytest.
4. **Frontend:** Start the Streamlit UI using `app.py`.

## Troubleshooting

- **Port already in use:** Choose another available port for the main API.
- **Module not found:** Run `uv sync` to install project dependencies.
- **Authentication errors:** Ensure the authentication server is running before accessing the main application.
- **Test failures:** Check the error messages and verify that the required backend services and environment variables are configured correctly.