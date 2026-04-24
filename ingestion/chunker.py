import re


def clean_legal_text(text: str) -> str:
    """
    Bersihkan noise dari PDF akta notaris Indonesia.
    Hapus garis dash berulang, spasi berlebih, tapi pertahankan struktur pasal.
    """
    text = re.sub(r'-{2,}', ' ', text)

    text = re.sub(r' {2,}', ' ', text)

    lines = []
    for line in text.splitlines():
        line = line.strip()
        if len(line) > 3:
            lines.append(line)

    return '\n'.join(lines)


def detect_document_language(text: str) -> str:
    """Deteksi bahasa dokumen untuk chunking strategy yang tepat."""
    indonesian_markers = ['pasal', 'perseroan', 'pemegang saham', 'direksi', 'akta']
    english_markers    = ['article', 'company', 'shareholder', 'director', 'deed']

    text_lower = text.lower()
    id_count = sum(1 for m in indonesian_markers if m in text_lower)
    en_count = sum(1 for m in english_markers if m in text_lower)

    return 'id' if id_count >= en_count else 'en'


def legal_chunker(text: str, max_words: int = 350) -> list[dict]:
    """
    Legal-aware chunker — split berdasarkan struktur Pasal/Article.

    Strategy:
    1. Deteksi bahasa dokumen
    2. Split by Pasal/Article sebagai unit utama
    3. Kalau satu Pasal terlalu panjang, split lagi by ayat (1), (2), dst
    4. Tiap chunk membawa label section yang jelas
    """
    lang    = detect_document_language(text)
    chunks  = []
    index   = 0

    def _truncate_label(label: str, max_chars: int = 60) -> str:
        """Potong section label yang terlalu panjang."""
        label = label.strip()
        if len(label) > max_chars:
            return label[:max_chars].rsplit(' ', 1)[0] + '...'
        return label

    if lang == 'id':
        pasal_pattern = r'((?:PASAL|Pasal)\s+\d+[A-Z]?(?:[^\n]*)?)'
        ayat_pattern  = r'(\(\d+\))'
    else:
        pasal_pattern = r'((?:Article|ARTICLE)\s+\d+[A-Z]?(?:[^\n]*)?)'
        ayat_pattern  = r'(\(\d+\)|\d+\.)'

    parts = re.split(pasal_pattern, text)

    if parts[0].strip():
        preamble_text = parts[0].strip()
        preamble_words = preamble_text.split()

        if len(preamble_words) > max_words:
            mid = len(preamble_words) // 2
            chunks.append({
                'chunk_index'  : index,
                'text'         : ' '.join(preamble_words[:mid]),
                'section_label': _truncate_label('Pembukaan (Bagian 1)'),
                'chunk_type'   : 'preamble',
                'token_count'  : mid
            })
            index += 1
            chunks.append({
                'chunk_index'  : index,
                'text'         : ' '.join(preamble_words[mid:]),
                'section_label': _truncate_label('Pembukaan (Bagian 2)'),
                'chunk_type'   : 'preamble',
                'token_count'  : len(preamble_words) - mid
            })
            index += 1
        else:
            chunks.append({
                'chunk_index'  : index,
                'text'         : preamble_text,
                'section_label': _truncate_label('Pembukaan'),
                'chunk_type'   : 'preamble',
                'token_count'  : len(preamble_words)
            })
            index += 1

    i = 1
    while i < len(parts):
        if re.match(pasal_pattern, parts[i], re.IGNORECASE):
            pasal_label   = parts[i].strip()
            pasal_content = parts[i + 1].strip() if i + 1 < len(parts) else ""
            i += 2

            if not pasal_content:
                continue

            full_text  = f"{pasal_label}\n{pasal_content}"
            word_count = len(full_text.split())

            chunk_type = _detect_chunk_type(pasal_label, pasal_content)

            if word_count <= max_words:
                chunks.append({
                    'chunk_index'  : index,
                    'text'         : full_text,
                    'section_label': _truncate_label(pasal_label),
                    'chunk_type'   : chunk_type,
                    'token_count'  : word_count
                })
                index += 1

            else:
                ayat_parts = re.split(ayat_pattern, pasal_content)
                current_text  = f"{pasal_label}\n"
                current_words = len(current_text.split())
                ayat_buffer   = []

                j = 0
                while j < len(ayat_parts):
                    if re.match(ayat_pattern, ayat_parts[j]):
                        ayat_num     = ayat_parts[j]
                        ayat_content = ayat_parts[j + 1] if j + 1 < len(ayat_parts) else ""
                        ayat_text    = f"{ayat_num} {ayat_content}".strip()
                        ayat_words   = len(ayat_text.split())
                        j += 2

                        if current_words + ayat_words > max_words and ayat_buffer:
                            # Simpan buffer yang ada
                            chunks.append({
                                'chunk_index'  : index,
                                'text'         : current_text.strip(),
                                'section_label': _truncate_label(f"{pasal_label} (Lanjutan {len(ayat_buffer)})"),
                                'chunk_type'   : chunk_type,
                                'token_count'  : current_words
                            })
                            index += 1
                            current_text  = f"{pasal_label}\n{ayat_text}\n"
                            current_words = len(current_text.split())
                            ayat_buffer   = [ayat_num]
                        else:
                            current_text  += f"{ayat_text}\n"
                            current_words += ayat_words
                            ayat_buffer.append(ayat_num)
                    else:
                        segment = ayat_parts[j].strip()
                        if segment:
                            current_text  += f"{segment}\n"
                            current_words += len(segment.split())
                        j += 1

                if current_text.strip():
                    chunks.append({
                        'chunk_index'  : index,
                        'text'         : current_text.strip(),
                        'section_label': _truncate_label(pasal_label if not ayat_buffer else f"{pasal_label} (Penutup)"),
                        'chunk_type'   : chunk_type,
                        'token_count'  : current_words
                    })
                    index += 1
        else:
            i += 1

    return chunks


def _detect_chunk_type(label: str, content: str) -> str:
    """Deteksi tipe chunk berdasarkan label dan konten Pasal."""
    label_lower   = label.lower()
    content_lower = content.lower()

    definition_keywords = ['definisi', 'ketentuan umum', 'pengertian', 'definition', 'general provisions']
    if any(k in label_lower or k in content_lower for k in definition_keywords):
        return 'definition'

    preamble_keywords = ['nama', 'tempat kedudukan', 'domicile', 'name and']
    if any(k in label_lower for k in preamble_keywords):
        return 'identity'

    capital_keywords = ['modal', 'investasi', 'saham', 'capital', 'investment', 'shares']
    if any(k in label_lower or k in content_lower[:100] for k in capital_keywords):
        return 'capital'

    governance_keywords = ['direksi', 'komisaris', 'organisasi', 'director', 'commissioner', 'organization']
    if any(k in label_lower or k in content_lower[:100] for k in governance_keywords):
        return 'governance'

    dissolution_keywords = ['pembubaran', 'likuidasi', 'dissolution', 'liquidation']
    if any(k in label_lower or k in content_lower[:100] for k in dissolution_keywords):
        return 'dissolution'

    return 'clause'


def simple_chunker(text: str, max_words: int = 300, overlap_words: int = 30) -> list[dict]:
    """Fallback chunker untuk dokumen tanpa struktur Pasal."""
    paragraphs = [p.strip() for p in text.split('\n\n') if len(p.strip().split()) >= 5]
    chunks     = []
    current    = []
    index      = 0

    for para in paragraphs:
        words = para.split()
        if len(current) + len(words) > max_words and current:
            chunks.append({
                'chunk_index'  : index,
                'text'         : ' '.join(current),
                'section_label': f'Bagian {index + 1}',
                'chunk_type'   : 'clause',
                'token_count'  : len(current)
            })
            index += 1
            current = current[-overlap_words:] + words
        else:
            current.extend(words)

    if current:
        chunks.append({
            'chunk_index'  : index,
            'text'         : ' '.join(current),
            'section_label': f'Bagian {index + 1}',
            'chunk_type'   : 'clause',
            'token_count'  : len(current)
        })

    return chunks