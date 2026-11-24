# Windows Word sign-off

Test **Kruti Devansh 010 Regular with the र-based ₹** in desktop Word on Windows 11.
Save the test document and PDF in a private local folder.

1. **Install and select.** Install [Kruti-Devansh-010-Regular.ttf](../Fonts/Kruti-Devansh-010-Regular.ttf)
   in Windows, replacing any older revision, then restart Word. In a new blank document, select **Kruti Devansh 010** with the
   **Regular** style. If Word exposes a separate complex-script font field, check that it also
   uses **Kruti Devansh 010** for Hindi. Keep the matching [font checksum](../SHA256SUMS)
   with the test record. [Microsoft font installation guide](https://support.microsoft.com/en-us/word/add-a-font)
2. **Paste and edit.** Paste [the test text](Test-Text.txt) as plain text, select the test text,
   and apply **Kruti Devansh 010**. With Hindi input active, type or edit at least one Hindi word
   and one amount. Compare the noncurrency text with the [base specimen](Kruti-Devansh-010-Regular-specimen.pdf).
   Check `मनुष्य`, `चञ्चल`, `अङ्क`, pre-base `ि`, reph, nukta, and the distinct joined
   `क्‍ष` and unjoined `क्‌ष` forms. Both digit sequences should stay in order.
3. **Check the rupee and fallback.** Confirm that `₹१२३.४५` has two separated bars on `₹`.
   Check the decimal point, danda, double danda, and the nonbreaking space on the final line.
   The English sample should remain legible in a fallback font.
4. **Check size and layout.** Try 8, 10, 12, 24, 48, and 72 pt. Check the marks above and below
   the letters for clipping. Use two pages or a manual page break to check wrapping and
   pagination. Save as DOCX, close and reopen it, then confirm the font, text, and page breaks.
5. **Check print preview and PDF.** Use **File → Print** to preview every page. Export a local PDF
   from Word with **Document structure tags for accessibility** enabled. Reopen it and confirm
   the same page count, shapes, and line breaks. Copy `हिन्दी`, `मनुष्य`, `चञ्चल`, and `₹१२३.४५`
   into a plain-text editor and compare each with the source. Record the exact copied text for
   `हिन्दी`, which remains open for this Windows check. If your PDF viewer lists fonts,
   look for **KrutiDevansh010-Regular** as an embedded font or subset. [Print preview](https://support.microsoft.com/en-us/word/print-a-document-in-word) · [PDF export](https://support.microsoft.com/en-us/word/export-word-document-as-pdf)

Record the Windows build from `winver`, the exact version and build from **File → Account →
About Word**, your name, date, and pass or fail for each step. Keep the DOCX, PDF, and any
screenshots together as evidence. For any failure, note the exact text, point size, and step.
