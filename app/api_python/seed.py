"""
ZEUS SAAS - Database Seeding
Populates the database with initial demo data
"""
import sys
import uuid
from datetime import datetime

sys.path.insert(0, '/mnt/agents/output/app/api_python')

from database import SessionLocal, init_db
from models import Profile, Instance, InstanceUser, InstanceApiKey, Conversation, Message


def seed_database():
    """Seed database with demo data"""
    init_db()
    db = SessionLocal()

    try:
        # Check if already seeded
        if db.query(Instance).first():
            print("Database already seeded. Skipping...")
            db.close()
            return

        print("Seeding database...")

        # Create admin profile
        admin_id = uuid.uuid4()
        admin_profile = Profile(
            id=admin_id,
            full_name="Administrador Zeus",
            avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=admin",
            role="super_admin"
        )
        db.add(admin_profile)

        # Create agent profile
        agent_id = uuid.uuid4()
        agent_profile = Profile(
            id=agent_id,
            full_name="Agente de Atendimento",
            avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=agent",
            role="standard_user"
        )
        db.add(agent_profile)
        db.flush()

        # Create demo instance
        instance_id = uuid.uuid4()
        instance = Instance(
            id=instance_id,
            name="Empresa Demo Telecom",
            subdomain="telecom",
            api_type="open_source",
            whatsapp_status="connected",
            whatsapp_instance_key="zeus_demo_telecom_001",
            ai_system_prompt="Você é o Zeus, assistente virtual inteligente da Empresa Demo Telecom. Você atende clientes com cordialidade e eficiência."
        )
        db.add(instance)
        db.flush()

        # Create instance user
        instance_user = InstanceUser(
            id=uuid.uuid4(),
            instance_id=instance_id,
            user_id=admin_id,
            role="instance_admin"
        )
        db.add(instance_user)

        # Create API key
        api_key = InstanceApiKey(
            id=uuid.uuid4(),
            instance_id=instance_id,
            key_token="z_live_demo_telecom_key_12345",
            name="Chave de Produção"
        )
        db.add(api_key)

        # Create demo conversations
        conv1_id = uuid.uuid4()
        conv1 = Conversation(
            id=conv1_id,
            instance_id=instance_id,
            customer_jid="554199999999@s.whatsapp.net",
            customer_name="Anthony Melk",
            status="human_required",
            assigned_agent_id=None
        )
        db.add(conv1)

        conv2_id = uuid.uuid4()
        conv2 = Conversation(
            id=conv2_id,
            instance_id=instance_id,
            customer_jid="5511988888888@s.whatsapp.net",
            customer_name="Carlos Silva (Lead)",
            status="ia_active",
            assigned_agent_id=None
        )
        db.add(conv2)

        conv3_id = uuid.uuid4()
        conv3 = Conversation(
            id=conv3_id,
            instance_id=instance_id,
            customer_jid="5541888777666@s.whatsapp.net",
            customer_name="Maria Oliveira",
            status="human_active",
            assigned_agent_id=agent_id
        )
        db.add(conv3)
        db.flush()

        # Create demo messages for conv1
        messages_data = [
            (conv1_id, "msg_001", "customer", None, "Olá, gostaria de saber mais sobre o plano empresarial", "text"),
            (conv1_id, "msg_002", "ia", None, "Claro! Temos planos a partir de R$99/mês. Quer que eu envie os detalhes?", "text"),
            (conv1_id, "msg_003", "customer", None, "Quero falar com um atendente", "text"),
            (conv2_id, "msg_004", "customer", None, "Obrigado pela informação!", "text"),
            (conv2_id, "msg_005", "ia", None, "Por nada! Se precisar de mais ajuda, é só chamar.", "text"),
            (conv3_id, "msg_006", "customer", None, "Meu internet está lenta", "text"),
            (conv3_id, "msg_007", "agent", agent_id, "Vou verificar sua conexão. Qual seu endereço?", "text"),
            (conv3_id, "msg_008", "customer", None, "Rua das Flores, 123", "text"),
        ]

        for conv_id, msg_id, sender, agent, content, media in messages_data:
            msg = Message(
                id=uuid.uuid4(),
                conversation_id=conv_id,
                instance_id=instance_id,
                message_id_whatsapp=msg_id,
                sender_type=sender,
                agent_id=agent,
                content=content,
                media_type=media
            )
            db.add(msg)

        db.commit()
        print("Database seeded successfully!")
        print(f"Instance ID: {instance_id}")
        print(f"API Key: z_live_demo_telecom_key_12345")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
