\# DermAI – Task 1 Test Report



\## 1. Task Title

Finish the Runnable Application Foundation and Authentication



\## 2. Objective

To establish a working React frontend and FastAPI backend with secure user registration, login, authentication, and protected API endpoints.



\## 3. Technologies Used

\- Frontend: React, Vite, JavaScript, CSS

\- Backend: Python, FastAPI

\- Database: SQLite

\- Authentication: JWT (JSON Web Token)

\- Password Security: Argon2 hashing

\- API Testing: FastAPI Swagger UI



\## 4. Implementation Completed



1\. Configured the React frontend and FastAPI backend.

2\. Implemented user registration and login.

3\. Implemented secure password hashing using Argon2.

4\. Implemented JWT-based authentication.

5\. Protected upload and case-related API endpoints.

6\. Implemented case-level authorization to prevent unauthorized access.

7\. Configured CORS for local frontend-backend communication.

8\. Kept secret keys and database configuration outside committed source code.

9\. Added dependency and setup instructions in README.md.



\## 5. Validation and Testing



| Test Case | Expected Result | Status |

|---|---|---|

| Backend startup | Server starts successfully | Passed |

| Frontend startup | React application opens | Passed |

| User registration | New user registered | Passed |

| Valid login | Authentication successful | Passed |

| Invalid login | Login rejected | Passed |

| Protected endpoint without token | Access denied | Passed |

| Protected endpoint with valid token | Access granted | Passed |

| Cross-user case access | Unauthorized access denied | Passed |

| Frontend production build | Build completed successfully | Passed |

| Backend syntax check | No syntax errors | Passed |



\## 6. Build Verification



Frontend command:

`npm run build`



Result: Production build completed successfully using Vite.



Backend command:

`python -m py\_compile main.py database.py`



Result: No syntax errors.



\## 7. Security Measures



\- Passwords are stored as Argon2 hashes.

\- JWT tokens are used for authenticated requests.

\- Protected endpoints require valid authentication.

\- Case ownership is checked before allowing access.

\- Secret keys are configured through environment variables.

\- Database files and uploaded files are excluded through `.gitignore`.



\## 8. Conclusion



The DermAI application foundation and authentication system have been implemented successfully. The frontend and backend are independently runnable, user authentication is working, and protected API endpoints enforce access control.



\*\*Task 1 implementation and listed validation tests completed successfully.\*\*

