"""
backend.apps.image.stores.deleted_storage_file
"""

from backend.apps.feedback.stores.protocols import FeedbacksProtocol
from backend.apps.image.stores.protocols import (
    ImagesStorageServiceProtocol,
    StorageDeletedFilesProtocol,
)
from backend.main import settings
from backend.main.logging import logger
from backend.reflow import Flowable


class DeletedImage(Flowable):
    """
    FeedbacksProtocol |
    ImagesStorageServiceProtocol -> ( DeletedImage ) ->
        StorageDeletedFilesProtocol
    """

    # Inputs
    _feedbacks: FeedbacksProtocol
    _images_storage_service: ImagesStorageServiceProtocol

    async def output(self) -> StorageDeletedFilesProtocol:
        """
        Producing strongly typed output for other step-components

        Example of the external API response on success:
        {
            'error': None,
             'response':
                {'successfullyDeletedFileIds':
                    [
                        '5f1578c02f49a711ef8b00b0',
                        '5f1578bf50a7e825025cabda'
                    ]
                }
        }

        Example of the external API response on failure:
        {
            'error':
                '{"message":"FileIds should be an Array.","help":"For support kindly contact us at
                support@imagekit.io .","reason":"SAME_SOURCE_AND_DESTINATION"}',  --> serialized object as string
            'response': None
        }
        """

        feedbacks = self._feedbacks.feedbacks

        if settings.MOCK_IMAGEKIT:
            # do not use imagekitio real client, used for cypress tests in CI
            return StorageDeletedFilesProtocol(are_files_deleted=True)

        if feedbacks:
            if len(feedbacks) > 1:
                # call bulk delete if there are more than one images to delete
                method = 'bulk_file_delete'
                images_to_delete_ids = [
                    feedback.avatar_image_id
                    for feedback in feedbacks
                    if feedback.avatar_image_id
                ]
            else:
                # call single delete if there is only one images to delete
                # SDK client's bulk method doesn't accept an array with one element
                method = 'delete_file'
                images_to_delete_ids = feedbacks[0].avatar_image_id

            if not images_to_delete_ids:
                return StorageDeletedFilesProtocol(are_files_deleted=False)

            try:
                client = self._images_storage_service.client
                getattr(client, method)(images_to_delete_ids)
                return StorageDeletedFilesProtocol(are_files_deleted=True)
            except Exception as exc:
                logger.error(exc)

        return StorageDeletedFilesProtocol(are_files_deleted=False)
