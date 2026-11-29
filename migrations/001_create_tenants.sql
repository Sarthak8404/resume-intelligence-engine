Create table tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name varchar(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);