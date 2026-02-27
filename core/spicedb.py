from django.conf import settings
from authzed.api.v1 import (
    InsecureClient,
    CheckPermissionRequest,
    CheckPermissionResponse,
    Consistency,
    ObjectReference,
    Relationship,
    RelationshipUpdate,
    SubjectReference,
    WriteRelationshipsRequest,
    WriteSchemaRequest,
    ReadSchemaRequest,
    DeleteRelationshipsRequest,
    RelationshipFilter,
)


def get_client() -> InsecureClient:
    return InsecureClient(
        target=settings.SPICEDB_TARGET,
        token=settings.SPICEDB_TOKEN,
    )


def write_schema(schema: str) -> None:
    client = get_client()
    client.WriteSchema(WriteSchemaRequest(schema=schema))


def read_schema() -> str:
    client = get_client()
    resp = client.ReadSchema(ReadSchemaRequest())
    return resp.schema_text


def write_relationship(
    resource_type: str,
    resource_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
) -> None:
    client = get_client()
    client.WriteRelationships(
        WriteRelationshipsRequest(
            updates=[
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=resource_type, object_id=resource_id
                        ),
                        relation=relation,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=subject_type, object_id=subject_id
                            )
                        ),
                    ),
                )
            ]
        )
    )


def delete_relationship(
    resource_type: str,
    resource_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
) -> None:
    client = get_client()
    client.WriteRelationships(
        WriteRelationshipsRequest(
            updates=[
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_DELETE,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=resource_type, object_id=resource_id
                        ),
                        relation=relation,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=subject_type, object_id=subject_id
                            )
                        ),
                    ),
                )
            ]
        )
    )


def delete_all_relationships(resource_type: str, relation: str) -> None:
    client = get_client()
    client.DeleteRelationships(
        DeleteRelationshipsRequest(
            relationship_filter=RelationshipFilter(
                resource_type=resource_type,
                optional_relation=relation,
            )
        )
    )


def check_permission(
    resource_type: str,
    resource_id: str,
    permission: str,
    subject_type: str,
    subject_id: str,
) -> bool:
    client = get_client()
    resp = client.CheckPermission(
        CheckPermissionRequest(
            resource=ObjectReference(
                object_type=resource_type, object_id=resource_id
            ),
            permission=permission,
            subject=SubjectReference(
                object=ObjectReference(
                    object_type=subject_type, object_id=subject_id
                )
            ),
            consistency=Consistency(fully_consistent=True),
        )
    )
    return resp.permissionship == CheckPermissionResponse.PERMISSIONSHIP_HAS_PERMISSION


def write_relationships_bulk(tuples: list[dict]) -> None:
    client = get_client()
    updates = []
    for t in tuples:
        updates.append(
            RelationshipUpdate(
                operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                relationship=Relationship(
                    resource=ObjectReference(
                        object_type=t["resource_type"],
                        object_id=t["resource_id"],
                    ),
                    relation=t["relation"],
                    subject=SubjectReference(
                        object=ObjectReference(
                            object_type=t["subject_type"],
                            object_id=t["subject_id"],
                        )
                    ),
                ),
            )
        )
    if updates:
        client.WriteRelationships(WriteRelationshipsRequest(updates=updates))
