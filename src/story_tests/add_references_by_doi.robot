*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Input DOI Leads To Create Page
    Go To Create By DOI Page
    Fill DOI Form
    Submit DOI Form
    Page Create Should Be Open

Adding An Article To The System Using DOI
    Go To Create By DOI Page
    Fill DOI Form
    Submit DOI Form
    Submit Reference Form
    Article Reference Should Be Visible In Reference List

Input DOI Leads To Prefilled Form
    Go To Create By DOI Page
    Fill DOI Form
    Submit DOI Form
    Page Create Should Be Open
    DOI Reference Fields Should Be Prefilled


*** Keywords ***
Page Create Should Be Open
    ${page_title}=  Get Text  title
    Should Contain  ${page_title}  Add reference
    
Go To Create Page
    Go To    ${CREATE_URL}
    Wait For Elements State    form    visible

Go To Home Page
    Go To    ${HOME_URL}

Go To Create By DOI Page
    Go To    ${CREATE_DOI_URL}

Fill DOI Form
    Fill Text    input[name="doi"]  10.1145/3767157

Submit DOI Form
    Click    button[type="submit"]

Submit Reference Form
    Click    button[type="submit"]
    Wait For Load State    networkidle

Article Reference Should Be Visible In Reference List
    ${page_text}=    Get Text    body
    Should Contain    ${page_text}    How Do Machine Learning Models Change?

DOI Reference Fields Should Be Prefilled
    ${title}=  Get Attribute  input[name="name"]  value
    Should Be Equal  ${title}  How Do Machine Learning Models Change?

    ${author}=  Get Attribute  input[name="author"]  value
    Should Be Equal  ${author}  Castaño, Joel and Cabañas, Rafael and Salmerón, Antonio and Lo, David and Martínez-Fernández, Silverio

    ${journal}=  Get Attribute  input[name="journal"]  value
    Should Be Equal  ${journal}  ACM Transactions on Software Engineering and Methodology

    ${year}=  Get Attribute  input[name="publish_year"]  value
    Should Be Equal  ${year}  2026

    ${month}=  Get Attribute  input[name="publish_month"]  value
    Should Be Equal  ${month}  June

    ${volume}=  Get Attribute  input[name="volume"]  value
    Should Be Equal  ${volume}  35

    ${number}=  Get Attribute  input[name="number"]  value
    Should Be Equal  ${number}  7

    ${pages}=  Get Attribute  input[name="pages"]  value
    Should Be Equal  ${pages}  1–50

    ${doi}=  Get Attribute  input[name="doi"]  value
    Should Be Equal  ${doi}  10.1145/3767157

    ${url}=  Get Attribute  input[name="url"]  value
    Should Be Equal  ${url}  http://dx.doi.org/10.1145/3767157

    ${issn}=  Get Attribute  input[name="issn"]  value
    Should Be Equal  ${issn}  1557-7392
