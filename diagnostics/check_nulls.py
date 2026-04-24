# check_nulls.py
import os
from dotenv import load_dotenv
load_dotenv()
from supabase import create_client

sb = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

total    = sb.table("document_chunks").select("id", count="exact").execute()
has_emb  = sb.table("document_chunks").select("id", count="exact").not_.is_("embedding", "null").execute()
null_emb = sb.table("document_chunks").select("id", count="exact").is_("embedding", "null").execute()

print(f"Total chunks    : {total.count}")
print(f"Ada embedding   : {has_emb.count}")
print(f"NULL embedding  : {null_emb.count}")