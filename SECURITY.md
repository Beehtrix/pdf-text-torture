# Security

The tool makes no network calls. `run` executes the command you give it, directly and without a shell, with your permissions. Extractors parse the PDFs in their own process.

The generated PDFs contain no JavaScript, links, attachments or actions, and are meant to be structurally valid. If one crashes your extractor, please report that to the extractor's maintainers.

To report a vulnerability in this project, use **Security > Report a vulnerability** on the GitHub repository. Please do not open a public issue. The latest release is the only supported version.
