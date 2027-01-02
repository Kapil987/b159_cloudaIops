# HR Agent on Bedrock AgentCore

Upload one job description and many resumes. The app scores them, HR checks the list, and an agent books Zoom interviews and sends emails with Brevo.

This is the cloud version of `09_w_hr_agentic_workflow`, written again with much less code. The agent uses LangGraph, and LangSmith shows every step it takes.

## How it works

```mermaid
flowchart TD
    UI["Streamlit page<br/>app.py"] -- "1. PDFs" --> S["screen<br/>LLM reads, Python scores"]
    S -- "2. scores" --> HR{"HR checks<br/>and decides"}
    HR -- "3. approved list" --> C["contact<br/>one agent per candidate"]
    C --> Z["Zoom"]
    C --> B["Brevo email"]
    subgraph AC["Bedrock AgentCore (or your laptop)"]
        S
        C
    end
    S -.-> M["Bedrock model"]
    C -.-> M
    AC -. "traces" .-> L["LangSmith"]
```

Nothing is sent until a person clicks the button in step 3.

| Job | Who does it | Why |
|---|---|---|
| Read a messy PDF | LLM | Every resume looks different |
| Calculate the score | Python | Must be the same every time, and we must be able to explain it |
| Final decision | Person | It affects someone's career |
| Choose the tool, write friendly words | LLM agent | Good at language |
| Email address, time, Zoom link | Python | A wrong link is a real problem, so the LLM never writes it |

## Files, in teaching order

| File | What it shows | Needs AWS? |
|---|---|---|
| `agent/step1_read_pdf.py` | PDF to text to clean data | Yes |
| `agent/step2_score.py` | Scoring with plain Python | No |
| `agent/step3_zoom_and_email.py` | Calling the Zoom and Brevo APIs | No |
| `agent/step4_hr_agent.py` | A LangGraph agent with two tools | Yes |
| `agent/main.py` | The front door for AgentCore | Yes |
| `app.py` | The web page | Yes |
| `ui_style.py` | Only colours and cards for the web page. Skip it in class | No |
| `deploy.py` | Laptop to cloud in 5 steps | Yes |

Each step file runs alone, for example `uv run agent/step2_score.py`.

## Run on your laptop

You need [uv](https://docs.astral.sh/uv/) and AWS credentials that can use Bedrock.

```bash
cd 10_hr_agent_agentcore
copy .env.example .env
uv run test_basics.py
```

Terminal 1, the agent:

```bash
uv run agent/main.py
```

Terminal 2, the web page:

```bash
uv run streamlit run app.py
```

The panel at the top shows every step live. Upload the PDFs from `samples_practice/`. All people in it are invented. With the empty `.env`, Zoom gives a fake link and emails are a dry run, so you can practise safely.

### What you should see

| Resume | Match | Decision | Why it is in the samples |
|---|---|---|---|
| Aarav | 100% | selected | Writes "AWS Bedrock", the job says "Amazon Bedrock" |
| Meera | 80% | selected | Exactly on the limit |
| Neha | 60% | review | HR must decide |
| Rohan | 20% | rejected | Clear no |
| Vikram | 20% | review | Has hidden white text for the AI. Open the PDF and press Ctrl+A to see it |

80% or more is selected, 50% or less is rejected, and everything between goes to HR. HR can change any decision.

These two limits are the starting values. HR can move them with the slider on the page, and the decisions change at once without calling the AI again. A resume with a warning always stays in review, and a decision changed by hand stays as it is. To change the starting values, edit `SELECT_FROM` and `REJECT_TO` in `agent/step2_score.py`.

## Turn on real Zoom and email

`09_w_hr_agentic_workflow/GetBrevoAndZoomAPI.md` explains how to get the keys. Put them in `.env`. The Zoom names are now `ZOOM_ACCOUNT_ID`, `ZOOM_CLIENT_ID` and `ZOOM_CLIENT_SECRET`.

A Brevo key alone does not send anything. You also choose who receives the emails:

| In `.env` | Emails go to |
|---|---|
| `DEMO_EMAIL=you@gmail.com` | Only you. **Use this in class** |
| `SEND_TO_CANDIDATES=true` | The address in each resume |
| Both empty | Nobody (dry run) |

**Warning:** the resumes in `samples/` (copied from folder 09) contain real Gmail addresses. Do not use them with `SEND_TO_CANDIDATES=true`.

## See every step in LangSmith

1. Create a key at [smith.langchain.com](https://smith.langchain.com) under Settings > API Keys.
2. Put it in `.env` as `LANGSMITH_API_KEY`, then start the agent again.
3. Use the app, then open the project `hr-agent` in LangSmith.

You will see two kinds of traces:

```text
screen resumes                 contact candidates
  read Job                       contact Aarav Kapoor
  read Resume                      agent   picks create_meeting
  read Resume                      tools   create_meeting
  ...                              agent   writes the email
                                   tools   send_message
                                   agent   done
```

Click any line to see the prompt, the answer, the time and the tokens. There is no extra code for this. LangGraph sends its traces when the key exists, and `@traceable` in `main.py` only groups them under one title.

**Privacy:** traces contain names, email addresses and resume text, and LangSmith is outside your AWS account. Use the practice resumes only. The PDF files themselves are not sent. Without a key, nothing goes to LangSmith.

## Deploy to AgentCore

Your AWS user needs the permissions in `deploy_permissions.json`. An admin can add them in IAM > Users > Add permissions > Create inline policy > JSON.

```bash
uv run deploy.py
```

| Step | What happens |
|---|---|
| 1 | Puts the code and Linux libraries in one zip. No Docker |
| 2 | Uploads the zip to S3 |
| 3 | Saves the Zoom, Brevo and LangSmith keys in SSM Parameter Store as an encrypted `SecureString` (free) |
| 4 | Creates an IAM role with only the permissions the agent needs |
| 5 | Creates the agent and waits until it is `READY` |

Start `app.py` again and choose **AgentCore** in the sidebar. You do not need terminal 1 any more.

After you change code or `.env`, run `deploy.py` again. When class is over, delete everything:

```bash
uv run cleanup.py
```

The web page still runs on your laptop. AgentCore hosts agents, not web pages. To put the page online, see the next section.

## Put the web page on EC2

Only the page goes in the Docker image. The agent stays on AgentCore, so run `deploy.py` first. It writes `agent_arn.txt`, which tells the page which agent to call.

**1. Create an IAM role for EC2** (IAM > Roles > Create role > AWS service > EC2). Add this as an inline policy, with your own account number. The page gets its AWS access from this role, so never copy AWS keys to the machine.

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "bedrock-agentcore:InvokeAgentRuntime",
    "Resource": "arn:aws:bedrock-agentcore:us-east-1:YOUR_ACCOUNT:runtime/hr_agent-*"
  }]
}
```

**2. Launch the machine**

| Setting | Value |
|---|---|
| AMI | Amazon Linux 2023 |
| Type | `t3.small` |
| Security group | Port 22 and port 8501, both from **My IP** only |
| Advanced > IAM instance profile | The role from step 1 |
| Advanced > Metadata response hop limit | 2 (already the default on Amazon Linux 2023) |

**The page has no login.** Never open port 8501 to `0.0.0.0/0`, or anyone could read resumes and send emails.

**3. Copy the files and start it** (from this folder, in Git Bash)

```bash
ssh -i key.pem ec2-user@PUBLIC_IP "mkdir -p hr-agent"
scp -i key.pem -r Dockerfile .dockerignore requirements-ui.txt start_ui.sh app.py ui_style.py agent_arn.txt .streamlit agent ec2-user@PUBLIC_IP:hr-agent/
ssh -i key.pem ec2-user@PUBLIC_IP "bash hr-agent/start_ui.sh"
```

Open `http://PUBLIC_IP:8501`. The page starts again by itself after a reboot. Keep **AgentCore** selected in the sidebar, because **My laptop** has no agent to talk to on this machine.

If something fails, run `sudo docker logs hr-agent-ui`. After class, terminate the machine.

## If something fails

| Message | Fix |
|---|---|
| `AccessDeniedException ... bedrock-agentcore` | Add `deploy_permissions.json` to your AWS user |
| `AccessDeniedException` when reading a PDF | Your user cannot use this Bedrock model. Check `MODEL_ID` |
| `Unable to locate credentials` on EC2 | Attach the IAM role, and set the metadata hop limit to 2 |
| `Connection refused` on port 8080 | Start terminal 1, or choose AgentCore in the sidebar |
| `AccessDeniedException ... ssm` | Same fix. Check that the whole `deploy_permissions.json` was added |
| No traces in LangSmith | Check the key. If your account is in the EU, also set `LANGSMITH_ENDPOINT` |
| `No text found` | The PDF is a scanned image. This project does not do OCR |
| Brevo error 401 | Wrong key, or your IP address is not allowed in Brevo |
| Any error on AgentCore | CloudWatch > Log groups > `/aws/bedrock-agentcore/runtimes/hr_agent-...` |

## Questions for students

1. Why does the LLM not calculate the score?
2. The email tool has no "to" parameter. What could go wrong if it had one?
3. Why do we check our own log when the agent already said "done"?
4. Why is automatic retry turned off in `call_agent` in `app.py`?
5. Vikram's trick was caught by a list of phrases. How could someone get past it, and what still protects us?

## Real stories for the teaching script

| Story | Lesson | Where in the code |
|---|---|---|
| **Amazon, 2018.** Reuters reported that Amazon dropped an AI resume tool. It learned from ten years of mostly male resumes and gave lower scores to resumes with the word "women's". [CNBC / Reuters](https://www.cnbc.com/2018/10/10/amazon-scraps-a-secret-ai-recruiting-tool-that-showed-bias-against-women.html) | Use a score you can explain | `step2_score.py` |
| **Hidden white text, 2025.** Job seekers hid messages for the AI in their resumes. ManpowerGroup found hidden text in about 10% of the resumes it scans with AI. [The Star / New York Times](https://www.thestar.com.my/tech/tech-news/2025/10/09/recruiters-use-ai-to-scan-resumes-applicants-are-trying-to-trick-it) | A document is data, not instructions | `step1_read_pdf.py`, Vikram's resume |
| **McDonald's hiring chatbot, 2025.** Researchers opened an admin account of the McHire system with the password "123456". They estimated 64 million applicant records were reachable. The vendor, Paradox.ai, disputes that number. [TechCrunch](https://techcrunch.com/2025/07/11/ai-chatbots-simple-123456-password-risked-exposing-personal-data-of-millions-of-mcdonalds-job-applicants/) | Resumes are private data, so protect keys and logins | `deploy.py` steps 3 and 4 |
| **Mobley v. Workday, still in court.** Applicants say AI screening rejected them unfairly because of age. No final decision yet, so check the news before class. [SHRM](https://www.shrm.org/topics-tools/news/technology/workday-ai-lawsuit-wake-up-call-hr) | Keep a person in the decision | Step 2 of `app.py` |
