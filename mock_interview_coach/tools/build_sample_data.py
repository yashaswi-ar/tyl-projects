"""Builds the SAMPLE archive CSVs in ../data.

The questions are common campus-interview questions written for this demo.
The company tags, 'times_asked' counts, years and feedback themes are ILLUSTRATIVE,
not real recruitment records. Replace them with the institution's archive
(same column names) using the upload box in the app.

Keyword syntax used in expected_keywords:
    ';'  separates required concepts
    '|'  separates acceptable alternatives inside one concept
"""
import csv
import random
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
SE, DA, ANY = "Software Engineer", "Data Analyst", "Any"
ALL5 = ["TCS", "Infosys", "Wipro", "Cognizant", "Accenture"]

# (category, topic, difficulty, role, question, expected_keywords, follow_up, {company: times_asked})
Q = [
    # ---------------- Technical ----------------
    ("Technical", "OOP", 1, SE, "Explain the four pillars of object-oriented programming with an example.",
     "encapsulation;inheritance;polymorphism;abstraction;example|class|object",
     "How is abstraction different from encapsulation?", dict(TCS=14, Infosys=12, Wipro=9, Cognizant=10, Accenture=8)),
    ("Technical", "OOP", 2, SE, "What is the difference between an abstract class and an interface in Java?",
     "abstract method|abstract methods;multiple inheritance|implements;constructor|state|instance variable;default method|java 8",
     "Can an interface have a constructor? Why?", dict(TCS=8, Infosys=11, Wipro=6, Cognizant=7, Accenture=6)),
    ("Technical", "OOP", 2, SE, "Explain method overloading and method overriding.",
     "same name;different parameters|signature;compile time|compile-time;runtime|run time|run-time;inheritance|subclass|child",
     "Can we override a static method?", dict(TCS=9, Infosys=8, Wipro=7, Cognizant=6)),
    ("Technical", "OS", 1, SE, "What is the difference between a process and a thread?",
     "process;thread;memory|address space;shared|share;context switch|overhead|lightweight",
     "What is a deadlock and how can it be avoided?", dict(TCS=6, Infosys=7, Wipro=8, Cognizant=5, Accenture=5)),
    ("Technical", "OS", 2, SE, "What is a deadlock? State the necessary conditions for it.",
     "mutual exclusion;hold and wait;no preemption|non-preemptive|no pre-emption;circular wait",
     "How can deadlock be prevented?", dict(TCS=5, Infosys=5, Wipro=6)),
    ("Technical", "DBMS", 1, ANY, "Explain normalization and why it is used. Name the first three normal forms.",
     "redundancy;anomal;1nf|first normal form;2nf|second normal form;3nf|third normal form",
     "When might you denormalize a database?", dict(TCS=10, Infosys=9, Wipro=8, Cognizant=8, Accenture=7)),
    ("Technical", "SQL", 2, ANY, "What is the difference between INNER JOIN and LEFT JOIN? Give an example.",
     "inner join;left join;matching|common|match;null;all rows|all records|left table",
     "Write a query to find employees who do not belong to any department.", dict(TCS=9, Infosys=10, Wipro=7, Cognizant=9, Accenture=8)),
    ("Technical", "DBMS", 1, ANY, "What are the ACID properties of a database transaction?",
     "atomicity;consistency;isolation;durability",
     "What is a transaction isolation level?", dict(TCS=7, Infosys=6, Cognizant=6, Accenture=4)),
    ("Technical", "DBMS", 1, ANY, "What is the difference between a primary key and a unique key?",
     "primary key;unique;null;one|only one|single;multiple|many",
     "Can a foreign key reference a unique key?", dict(TCS=5, Wipro=6, Cognizant=5, Accenture=5)),
    ("Technical", "DSA", 1, SE, "Explain stack and queue. Where is each of them used?",
     "lifo|last in first out;fifo|first in first out;push|pop;enqueue|dequeue;undo|recursion|function call|bfs|scheduling",
     "How would you implement a queue using two stacks?", dict(TCS=8, Infosys=7, Wipro=6, Cognizant=6, Accenture=5)),
    ("Technical", "DSA", 1, SE, "What is the difference between an array and a linked list?",
     "contiguous|continuous;dynamic|size;insertion|deletion;random access|index;pointer|node",
     "When would you prefer a linked list over an array?", dict(TCS=9, Infosys=8, Wipro=7, Cognizant=7, Accenture=6)),
    ("Technical", "DSA", 2, SE, "Explain the time complexity of binary search and why it needs sorted data.",
     "log n|o(log n)|logarithmic;sorted;divide|half|middle;compare",
     "What happens if the array has duplicate elements?", dict(TCS=6, Infosys=7, Wipro=5, Cognizant=5)),
    ("Technical", "Java", 2, SE, "What is the difference between HashMap and Hashtable in Java?",
     "synchronized|thread-safe|thread safe;null;performance|faster|slower;key",
     "How does a HashMap handle collisions?", dict(TCS=6, Infosys=9, Cognizant=8, Accenture=4)),
    ("Technical", "Java", 1, SE, "What is the difference between == and equals() in Java?",
     "reference|address|memory;content|value;string;override|overrid",
     "What is the contract between equals() and hashCode()?", dict(TCS=7, Infosys=9, Wipro=6, Cognizant=7)),
    ("Technical", "Java", 2, SE, "Explain exception handling in Java. What are checked and unchecked exceptions?",
     "try;catch;finally;checked;unchecked|runtime;compile",
     "What is the difference between throw and throws?", dict(TCS=8, Infosys=8, Wipro=6, Cognizant=7, Accenture=5)),
    ("Technical", "Networks", 1, SE, "What is the difference between TCP and UDP?",
     "connection-oriented|connection oriented;connectionless;reliable|reliability;faster|speed|overhead;http|dns|streaming|video",
     "Which protocol does DNS mainly use and why?", dict(TCS=5, Infosys=6, Wipro=7, Cognizant=5, Accenture=6)),
    ("Technical", "Networks", 2, SE, "What happens when you type a URL in the browser and press Enter?",
     "dns;ip address|ip;tcp|connection;http|request;server;response|render",
     "Where does HTTPS come into this flow?", dict(Wipro=5, Cognizant=6, Accenture=7, Infosys=5)),
    ("Technical", "Web", 2, SE, "What is a REST API? Explain the common HTTP methods.",
     "stateless|client-server|client server;get;post;put;delete;json|resource|url",
     "What is the difference between PUT and PATCH?", dict(Cognizant=8, Accenture=8, Infosys=5, TCS=4)),
    ("Technical", "SDLC", 1, ANY, "What is the difference between the Waterfall and Agile models?",
     "sequential|phases|linear;iterative|sprint|incremental;change|flexib;customer|feedback|requirements",
     "What is a sprint and who takes part in a daily stand-up?", dict(TCS=8, Infosys=7, Wipro=7, Cognizant=6, Accenture=7)),
    ("Technical", "Git", 1, SE, "What is version control? Explain commit, branch and merge in Git.",
     "history|track;commit;branch;merge;collaborat|team",
     "What is a merge conflict and how do you resolve it?", dict(Cognizant=6, Accenture=7, Infosys=4)),
    ("Technical", "Programming basics", 1, SE, "Explain the difference between a compiler and an interpreter.",
     "translate|convert|whole|entire;line by line|line-by-line;machine code|bytecode;error|debug",
     "Is Java compiled or interpreted?", dict(TCS=7, Infosys=5, Wipro=6, Cognizant=4)),
    ("Technical", "DSA", 2, SE, "What is recursion? State its advantages and disadvantages.",
     "base case|termination;calls itself|itself;stack|memory;overflow|slow|overhead",
     "Write a recursive function for factorial.", dict(TCS=6, Infosys=6, Wipro=5, Cognizant=4)),
    ("Technical", "Databases", 2, ANY, "Explain the difference between SQL and NoSQL databases.",
     "relational|table;schema|flexible;scal;mongodb|document|key-value|key value;acid|consisten",
     "When would you choose MongoDB over MySQL?", dict(Cognizant=8, Accenture=7, Infosys=4)),
    ("Technical", "Cloud", 1, ANY, "What is cloud computing? Name the main service models.",
     "iaas;paas;saas;on-demand|on demand|pay|internet|scal",
     "Give one real example of each service model.", dict(Accenture=9, Cognizant=8, Wipro=5, TCS=6, Infosys=5)),
    # ---------------- Programming ----------------
    ("Programming", "Strings", 1, SE, "Write a program to check whether a string is a palindrome. Explain your approach.",
     "reverse|two pointer|two-pointer|compare;loop|while|for;o(n)|time complexity|linear;edge case|empty|case|ignore",
     "How will you handle spaces and upper/lower case letters?", dict(TCS=15, Infosys=12, Wipro=10, Cognizant=9, Accenture=8)),
    ("Programming", "Recursion", 1, SE, "Write a program to find the factorial of a number using both iteration and recursion.",
     "loop|iteration|iterative;recursion|recursive;base case|0|1;overflow|long|big",
     "What is the largest n for which your program works with an int?", dict(TCS=12, Infosys=9, Wipro=10, Cognizant=6)),
    ("Programming", "Dynamic programming", 2, SE, "Write a program to print the Fibonacci series up to n terms. Can you optimise it?",
     "previous two|sum of;loop|iteration;recursion;memoization|dynamic programming|dp|cache;o(n)|exponential",
     "What is the time complexity of the plain recursive version?", dict(TCS=11, Infosys=10, Wipro=9, Cognizant=8, Accenture=6)),
    ("Programming", "Arrays", 2, SE, "Write a program to find the second largest element in an array without sorting.",
     "two variables|largest|max;single pass|one pass|o(n);compare|update;duplicate|equal|edge case",
     "What if all the elements are equal?", dict(TCS=8, Infosys=9, Wipro=7, Cognizant=7, Accenture=5)),
    ("Programming", "Linked list", 2, SE, "How do you reverse a singly linked list? Explain the steps.",
     "previous|prev;current|curr;next;pointer|link;o(n)|iterative|recursive",
     "How would you reverse it recursively?", dict(TCS=6, Infosys=7, Wipro=5, Cognizant=5)),
    ("Programming", "Math", 1, SE, "Write a program to check whether a number is prime. How can you make it efficient?",
     "divisible|divide|modulo|%;square root|sqrt;loop|iterate;1|edge|less than 2",
     "How would you print all primes up to n efficiently?", dict(TCS=13, Infosys=9, Wipro=8, Cognizant=7, Accenture=5)),
    ("Programming", "Arrays", 2, SE, "Find the missing number in an array containing numbers 1 to n.",
     "sum|formula|n(n+1)/2;xor|hash|set;o(n);subtract|difference",
     "What if two numbers are missing?", dict(TCS=7, Infosys=8, Wipro=6, Cognizant=6)),
    ("Programming", "Sorting", 1, SE, "Explain how bubble sort works and state its time complexity.",
     "adjacent|compare|swap;pass|iteration|repeat;o(n^2)|n squared|n2|quadratic|o(n2);best case|already sorted|optimi",
     "Which sorting algorithm would you use for a large dataset and why?", dict(TCS=8, Infosys=6, Wipro=7, Cognizant=5)),
    ("Programming", "SQL", 2, ANY, "Write a SQL query to find the second highest salary from an Employee table.",
     "max|limit|offset|rank|dense_rank|subquery|nested;salary;order by|desc|distinct|<",
     "How would you find the Nth highest salary?", dict(TCS=9, Infosys=10, Wipro=8, Cognizant=9, Accenture=7)),
    ("Programming", "Strings", 1, SE, "Count the frequency of each character in a string. Explain your approach.",
     "hashmap|map|dictionary|array|count;loop|iterate|traverse;o(n)|linear;increment|frequency",
     "Which character is repeated the most? How will you find it?", dict(TCS=8, Infosys=7, Wipro=6, Cognizant=6, Accenture=5)),
    ("Programming", "Pandas", 2, DA, "In pandas, how would you find the top 5 products by total sales?",
     "groupby|group by;sum;sort_values|sort|nlargest|head;sales",
     "How would you do the same in SQL?", dict(Accenture=7, Cognizant=7, Infosys=5, TCS=4)),
    # ---------------- Aptitude ----------------
    ("Aptitude", "Time and distance", 1, ANY, "A train 150 metres long passes a pole in 15 seconds. What is its speed in km/h? Explain your steps.",
     "10;36;speed|distance|time",
     "How long will it take to cross a 250 m platform at this speed?", dict(TCS=10, Infosys=11, Wipro=9, Cognizant=7, Accenture=6)),
    ("Aptitude", "Time and work", 1, ANY, "If 6 workers can finish a job in 12 days, how many days will 9 workers take?",
     "8;inverse|man-days|man days|work|72;proportion",
     "How many days would 4 workers take?", dict(TCS=9, Infosys=10, Wipro=8, Cognizant=8, Accenture=5)),
    ("Aptitude", "Percentages", 1, ANY, "The price of an item is increased by 20% and then decreased by 20%. What is the net change?",
     "4;decrease|loss|less;96|0.96|1.2|0.8",
     "Would the answer change if the order of the two changes were reversed?", dict(TCS=8, Infosys=9, Wipro=7, Cognizant=6, Accenture=5)),
    ("Aptitude", "Number series", 1, ANY, "Find the next number in the series 2, 6, 12, 20, 30, ? and explain the pattern.",
     "42;difference|differences|n(n+1)|consecutive",
     "What is the 10th term of this series?", dict(TCS=11, Infosys=12, Wipro=9, Cognizant=8, Accenture=6)),
    ("Aptitude", "Time and work", 2, ANY, "A and B can complete a work in 10 and 15 days respectively. In how many days will they finish it together?",
     "6;1/10|rate|per day;1/15|combined|together|lcm|30",
     "If A leaves after 2 days, how many more days will B need to finish the rest?", dict(TCS=9, Infosys=8, Wipro=8, Cognizant=7, Accenture=4)),
    ("Aptitude", "Probability", 2, ANY, "What is the probability of getting a sum of 7 when two fair dice are rolled?",
     "6/36|1/6;36|total outcomes;favourable|favorable|combinations|pairs",
     "What is the probability of getting a sum of 8?", dict(TCS=6, Infosys=7, Wipro=6, Cognizant=5, Accenture=4)),
    ("Aptitude", "Interest", 1, ANY, "What is the simple interest on Rs 5,000 at 8% per annum for 3 years? State the formula.",
     "1200|1,200;p*r*t|formula|principal;100",
     "How does compound interest differ from simple interest?", dict(TCS=6, Infosys=7, Wipro=7, Cognizant=5)),
    # ---------------- Behavioural ----------------
    ("Behavioural", "Teamwork", 2, ANY, "Tell me about a time you worked in a team and faced a conflict. How did you resolve it?",
     "situation|context;task|my role|responsibility;action|i decided|i talked|discussed;result|outcome|learned",
     "What would you do differently now?", dict(TCS=10, Infosys=9, Wipro=8, Cognizant=9, Accenture=12)),
    ("Behavioural", "Projects", 2, ANY, "Describe a challenging project you worked on. What was your contribution?",
     "project;challenge|problem|difficult;contribution|i developed|i built|my role;learned|result|outcome",
     "How did you test or validate your work?", dict(TCS=14, Infosys=12, Wipro=11, Cognizant=10, Accenture=9)),
    ("Behavioural", "Learning", 2, ANY, "Tell me about a time you failed or made a mistake. What did you learn?",
     "mistake|failed|failure;learn|lesson;improve|corrected|changed;responsib",
     "How did you make sure it did not happen again?", dict(TCS=6, Infosys=6, Wipro=5, Cognizant=7, Accenture=9)),
    ("Behavioural", "Time management", 1, ANY, "How do you manage your time when you have multiple deadlines?",
     "prioriti;plan|schedule|list;deadline;communicat|ask|help",
     "Give an example from your college life.", dict(TCS=7, Infosys=6, Wipro=6, Cognizant=7, Accenture=8)),
    ("Behavioural", "Learning", 1, ANY, "How do you keep yourself updated with new technologies?",
     "course|tutorial|documentation|blog|youtube;project|practice|hands-on|build;regular|daily|weekly|consistent",
     "What is the latest thing you learned on your own?", dict(TCS=6, Infosys=7, Wipro=6, Cognizant=8, Accenture=9)),
    # ---------------- HR ----------------
    ("HR", "Introduction", 1, ANY, "Tell me about yourself.",
     "education|college|degree|btech|b.e;skills|technolog;project;goal|interested|passion|looking",
     "Which of your skills do you consider your strongest?", dict(TCS=20, Infosys=19, Wipro=18, Cognizant=17, Accenture=18)),
    ("HR", "Motivation", 1, ANY, "Why do you want to join this company?",
     "company|organisation|organization;learn|growth|opportunity;skills|align|culture|values|training",
     "What do you know about the company's services or recent work?", dict(TCS=15, Infosys=14, Wipro=13, Cognizant=13, Accenture=14)),
    ("HR", "Self-awareness", 1, ANY, "What are your strengths and weaknesses?",
     "strength;weakness;improv|working on|overcome;example",
     "How are you working on that weakness?", dict(TCS=12, Infosys=11, Wipro=11, Cognizant=10, Accenture=10)),
    ("HR", "Goals", 1, ANY, "Where do you see yourself in five years?",
     "learn|grow|growth;skills|role|responsib;company|contribute|long-term|long term;lead|senior",
     "What are you doing now to reach that goal?", dict(TCS=9, Infosys=8, Wipro=9, Cognizant=8, Accenture=8)),
    ("HR", "Flexibility", 1, ANY, "Are you willing to relocate or work in shifts?",
     "yes|willing|open|flexible;relocat|shift;learn|company|requirement|adapt",
     "What concerns, if any, do you have about relocating?", dict(TCS=14, Infosys=9, Wipro=12, Cognizant=11, Accenture=10)),
    ("HR", "Closing", 1, ANY, "Do you have any questions for us?",
     "training|team|project|growth|career|process|technolog",
     "What would you like to learn in your first six months?", dict(TCS=6, Infosys=6, Wipro=5, Cognizant=7, Accenture=8)),
    # ---------------- Data Analyst role ----------------
    ("Technical", "SQL", 1, DA, "What is the difference between WHERE and HAVING in SQL?",
     "where;having;group by|aggregate|aggregat;before|after|filter",
     "Write a query to find departments that have more than 5 employees.", dict(TCS=6, Infosys=7, Cognizant=9, Accenture=9, Wipro=5)),
    ("Technical", "Data cleaning", 1, DA, "How do you handle missing values in a dataset?",
     "drop|remove|delete;impute|mean|median|mode|fill;understand|pattern|why|domain;null|nan|missing",
     "When is mean imputation a bad idea?", dict(Cognizant=9, Accenture=10, Infosys=6, TCS=5)),
    ("Technical", "Statistics", 1, DA, "Explain the difference between mean, median and mode. When is the median preferred?",
     "mean|average;median|middle;mode|most frequent;outlier|skew",
     "How does an outlier affect the mean?", dict(Cognizant=7, Accenture=8, Infosys=6, TCS=5)),
    ("Technical", "Machine learning", 2, DA, "What is the difference between supervised and unsupervised learning?",
     "label|labeled|labelled;classification|regression;clustering|unlabeled|unlabelled|pattern;example",
     "Give one example of each.", dict(Cognizant=8, Accenture=9, Infosys=7, TCS=5, Wipro=4)),
    ("Technical", "Data cleaning", 1, DA, "What is data cleaning? List the common techniques.",
     "duplicate;missing|null;inconsisten|format|standardi|normaliz;outlier|validation",
     "How would you detect outliers?", dict(Cognizant=7, Accenture=8, Infosys=5)),
    ("Technical", "Excel", 1, DA, "What is a pivot table and when would you use it?",
     "summar|aggregate|aggregat;rows|columns;excel|dataframe|pandas;group|analysis|report",
     "How would you build the same summary using pandas?", dict(Accenture=7, Cognizant=6, TCS=5, Infosys=4)),
    ("Technical", "Visualisation", 1, DA, "Explain the difference between a bar chart, a histogram and a scatter plot.",
     "bar|categor;histogram|distribution|frequency|bins;scatter|relationship|correlation|two variables",
     "Which chart would you use to show a trend over time?", dict(Accenture=7, Cognizant=7, Infosys=5)),
    ("Technical", "Machine learning", 2, DA, "What is overfitting and how can it be prevented?",
     "overfit|memoriz|training data;test|unseen|generaliz;cross-validation|cross validation|regulariz|more data|simplif|early stopping",
     "How can you detect overfitting from training and validation scores?", dict(Cognizant=6, Accenture=8, Infosys=5)),
]

# company -> list of (theme, linked_category, linked_topic, detail, mentions); total_records per company
FEEDBACK = {
    "TCS": (40, [
        ("Weak fundamentals", "Technical", "OOP", "Candidates struggled to explain OOP and DBMS basics in their own words.", 17),
        ("Basic coding with dry-run", "Programming", "Strings", "Simple programs were expected with a clear explanation and a dry-run on sample input.", 15),
        ("Aptitude speed", "Aptitude", "Time and work", "Rejections were common when basic aptitude problems took too long.", 12),
        ("Communication clarity", "HR", "Introduction", "Rambling or very short self-introductions were noted repeatedly.", 14),
        ("Relocation and shift flexibility", "HR", "Flexibility", "Hesitation about relocating or shifts counted against candidates.", 9),
    ]),
    "Infosys": (40, [
        ("Logical and aptitude reasoning", "Aptitude", "Number series", "Reasoning and number-series questions carried high weight.", 16),
        ("Java and SQL depth", "Technical", "Java", "Follow-ups on Java collections and SQL joins exposed shallow answers.", 15),
        ("Unstructured answers", "Behavioural", "Projects", "Candidates could not explain their own project end to end.", 13),
        ("Coding without edge cases", "Programming", "Arrays", "Solutions ignored empty input and duplicates.", 11),
        ("Communication clarity", "HR", "Introduction", "Answers lacked structure and examples.", 10),
    ]),
    "Wipro": (40, [
        ("Core CS basics", "Technical", "OS", "OS and DBMS fundamentals were probed repeatedly.", 14),
        ("Project understanding", "Behavioural", "Projects", "Candidates were asked to justify design choices in their projects.", 13),
        ("Programming logic", "Programming", "Recursion", "Recursion and iteration comparisons exposed weak logic.", 11),
        ("Flexibility", "HR", "Flexibility", "Willingness to relocate and learn new technology was checked in HR rounds.", 10),
        ("Aptitude accuracy", "Aptitude", "Percentages", "Careless calculation errors in percentage problems.", 8),
    ]),
    "Cognizant": (40, [
        ("Coding plus SQL", "Programming", "SQL", "Both a program and a SQL query were commonly asked in the same round.", 16),
        ("Cloud and modern stack awareness", "Technical", "Cloud", "Basic cloud and REST knowledge was expected even from freshers.", 12),
        ("Behavioural storytelling", "Behavioural", "Teamwork", "Answers without a clear situation, action and result were scored low.", 13),
        ("Communication clarity", "HR", "Introduction", "Spoken communication was assessed throughout the interview.", 12),
        ("Data basics", "Technical", "Data cleaning", "Data-analyst applicants were asked about missing values and SQL aggregation.", 8),
    ]),
    "Accenture": (40, [
        ("Scenario-based behavioural questions", "Behavioural", "Teamwork", "Conflict and failure scenarios were asked in almost every interview.", 18),
        ("Cloud and agile awareness", "Technical", "Cloud", "Cloud service models and Agile vocabulary were frequently checked.", 13),
        ("Communication and confidence", "HR", "Introduction", "Confident, structured delivery influenced the decision strongly.", 15),
        ("Curiosity and self-learning", "Behavioural", "Learning", "Candidates were asked how they keep learning new technology.", 11),
        ("Data and visualisation basics", "Technical", "Visualisation", "Data-analyst applicants were asked to choose suitable charts.", 7),
    ]),
}


def main():
    rnd = random.Random(2026)
    DATA.mkdir(exist_ok=True)
    rows, qid = [], 1
    for cat, topic, diff, role, q, kw, fu, comps in Q:
        for comp, times in comps.items():
            rows.append(dict(id=f"Q{qid:03d}", company=comp, role=role, category=cat, topic=topic,
                             difficulty=diff, year=rnd.choice([2019, 2020, 2021, 2022, 2023, 2024, 2025, 2025]),
                             times_asked=times, question=q, expected_keywords=kw, follow_up=fu))
            qid += 1
    with open(DATA / "sample_questions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    fb = []
    for comp, (total, items) in FEEDBACK.items():
        for theme, cat, topic, detail, n in items:
            fb.append(dict(company=comp, theme=theme, linked_category=cat, linked_topic=topic,
                           detail=detail, mentions=n, total_records=total))
    with open(DATA / "sample_feedback.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fb[0].keys()))
        w.writeheader()
        w.writerows(fb)
    print(len(rows), "question rows;", len(fb), "feedback rows")


if __name__ == "__main__":
    main()
