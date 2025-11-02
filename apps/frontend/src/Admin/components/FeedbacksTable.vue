<template>
  <div v-if="userFeedbacks" class="feedback-table">
    <div class="table-title">
      {{ $tc('admin.records_shown', userFeedbacks.length) }}
    </div>
    <div class="feedback-table-add">
      <WMButton
        small
        icon-class-name="fa-solid fa-circle-plus fa-sm"
        @click="onAddNewFeedback"
      >
        <span style="margin-left: 5px">{{ $t('tag.modal.button_text') }}</span>
      </WMButton>
    </div>
    <DataTable
      v-if="dataTable"
      :header-fields="tableLabels"
      :sort-field="tableSettings.sortField"
      :sort="tableSettings.sort"
      :data="dataTable"
      :is-loading="tableSettings.isLoading"
      :css="tableSettings.datatableCSS"
      class="feedback-table"
      :not-found-msg="$t('profile.history_page.no_history')"
      track-by="feedbackOrder"
      @on-update="updateSort"
    >
      <template #feedbackOrderSlot="props">
        <span>{{ props.rowData.feedbackOrder }}</span>
      </template>
      <template #userNameSlot="props">
        <span>{{ props.rowData.userName }}</span>
      </template>
      <template #userAvatarSlot="props">
        <img
          v-if="props.rowData.avatarLink"
          :src="`${props.rowData.avatarLink}?tr=w-100,h-100,fo-face`"
          alt="User Avatar"
          class="avatar lazy"
        />
      </template>
      <template #companyNameSlot="props">
        <span>{{ props.rowData.companyName }}</span>
      </template>
      <template #jobTitleSlot="props">
        <span>{{ props.rowData.jobTitle }}</span>
      </template>
      <template #feedbackSlot="props">
        <span class="feedback-text">{{ props.rowData.text }}</span>
      </template>
      <template #userRoleSlot="props">
        <span>{{ props.rowData.userRole }}</span>
      </template>
      <template #actionSlot="props">
        <div class="action-buttons">
          <WMButton
            small
            color="danger"
            icon-class-name="fa-solid fa-trash fa-sm"
            @click="onFeedbackDeleteRequest(props.rowData.feedbackOrder)"
          >
            <span style="margin-left: 5px">{{
              $t('admin.feedback.delete_feedback')
            }}</span>
          </WMButton>
          <WMButton
            small
            icon-class-name="fa-solid fa-pen fa-sm"
            style="margin-left: 10px"
            @click="onFeedbackUpdate(props.rowData)"
          >
            <span style="margin-left: 5px">{{
              $t('admin.feedback.update_feedback')
            }}</span>
          </WMButton>
        </div>
      </template>
    </DataTable>
    <DeleteConfirmation
      v-if="isDeleteConfirmationVisible"
      :action-button-text="
        $t('components.delete_confirmation.button_label_remove')
      "
      :description="
        $t('components.delete_confirmation.label_description')
      "
      @remove="onFeedbackDelete"
      @close="isDeleteConfirmationVisible = false"
    />
    <WMModal
      v-model="feedbackModalOpened"
      class="new-feedback-modal"
      @close="onModalClose"
    >
      <form
        class="new-feedback-form"
        @submit.prevent="
          feedbackFormMode === 'add' ? addNewFeedback($v) : editFeedback($v)
        "
      >
        <h1>
          {{
            feedbackFormMode === 'add'
              ? $t('admin.feedback.modal.title_add')
              : $t('admin.feedback.modal.title_edit')
          }}
        </h1>
        <div class="new-feedback-form__avatar">
          <span v-if="feedbackFormMode === 'add'">{{
            $t('admin.feedback.modal.upload_user_avatar')
          }}</span>
          <AvatarEditor
            v-model="avatarImage"
            :memorizable="true"
            image-type="feedback"
            @action="onAvatarChange"
          />
        </div>
        <WMInput
          v-model="$v.feedbackForm.userName.$model"
          class="new-feedback-form__user-name"
          placeholder="John Doe"
          :label="$t('admin.feedback.modal.user_name')"
          required
          :max-length="30"
        />
        <WMInput
          v-model="$v.feedbackForm.companyName.$model"
          class="new-feedback-form__company-name"
          placeholder="Incorporated Inc."
          :label="$t('admin.feedback.modal.company_name')"
          :max-length="30"
        />
        <WMInput
          v-model="$v.feedbackForm.jobTitle.$model"
          class="new-feedback-form__job-title"
          placeholder="Manager"
          :label="$t('admin.feedback.modal.job_title')"
          :max-length="30"
        />
        <WMSelect
          v-model="$v.feedbackForm.userRole.$model"
          class="new-feedback-form__user-role"
          inline
          :dropdown-data="selectData"
          :placeholder="$t('admin.feedback.user_role')"
        />
        <Textarea
          v-model="$v.feedbackForm.feedbackText.$model"
          class="new-feedback-form__feedback-text"
          required
          inline
          :max-length="500"
          :label-asterisk-right="true"
          :label="$t('admin.feedback.feedback')"
          :placeholder="$t('admin.feedback.feedback')"
        />
        <WMButton
          class="new-feedback-form__submit-button"
          straight
          :disabled="$v.feedbackForm.$invalid"
          :icon-class-name="
            $v.feedbackForm.$invalid ? '' : 'fa-solid fa-circle-plus'
          "
          small
        >
          <span :style="$v.feedbackForm.$invalid ? '' : 'margin-left: 5px'">
            {{
              feedbackFormMode === 'add'
                ? $t('admin.feedback.modal.add_button_text')
                : $t('admin.feedback.modal.edit_button_text')
            }}
          </span>
        </WMButton>
      </form>
    </WMModal>
  </div>
</template>

<script lang="ts">
import i18n from '@/i18n/i18n-setup';
import {
  computed,
  defineComponent,
  ref,
  watch,
  ComputedRef
} from '@vue/composition-api';
import { orderBy } from 'lodash';
import DataTable from '@/components/DataTable.vue';
import {
  useAddFeedbackMutation,
  useEditFeedbackMutation,
  useDeleteFeedbackMutation,
  useGetAllFeedbacksQuery,
  UserRoleState,
  Feedback
} from '@/generated-types/graphql.types';
import { FEEDBACK_DATA_TABLE_SETTINGS } from '@/Admin/const';
import DeleteConfirmation from '@/shared/components/DeleteConfirmation.vue';
import AvatarEditor from '@/Account/components/AvatarEditor.vue';
import { Validation, validationMixin } from 'vuelidate';
import { maxLength, required } from 'vuelidate/lib/validators';
import { feedbackFormType } from '@/Admin/admin.types';
import { Nullable, Undefined } from '@/typings/global';
import { Translation } from '@/typings/general';

const tableLabels: {
  name: string;
  label: Translation;
  sortable: boolean;
  customElement: string;
}[] = [
  {
    name: 'feedbackOrder',
    label: i18n.t('admin.feedback.order'),
    sortable: true,
    customElement: 'feedbackOrderSlot'
  },
  {
    name: 'userName',
    label: i18n.t('admin.feedback.user_name'),
    sortable: true,
    customElement: 'userNameSlot'
  },
  {
    name: 'userAvatar',
    label: i18n.t('admin.feedback.user_avatar'),
    sortable: false,
    customElement: 'userAvatarSlot'
  },
  {
    name: 'companyName',
    label: i18n.t('admin.feedback.company_name'),
    sortable: true,
    customElement: 'companyNameSlot'
  },
  {
    name: 'jobTitle',
    label: i18n.t('admin.feedback.company_position'),
    sortable: false,
    customElement: 'jobTitleSlot'
  },
  {
    name: 'userRole',
    label: i18n.t('admin.feedback.user_role'),
    sortable: true,
    customElement: 'userRoleSlot'
  },
  {
    name: 'feedback',
    label: i18n.t('admin.feedback.feedback'),
    sortable: false,
    customElement: 'feedbackSlot'
  },
  {
    name: 'action',
    label: i18n.t('admin.action'),
    sortable: false,
    customElement: 'actionSlot'
  }
];

const feedbackFormDraft = {
  userName: '',
  companyName: '',
  jobTitle: '',
  userRole: UserRoleState.Booker,
  feedbackText: ''
};

type DataTableType = {
  feedbackOrder: Undefined<number>;
  userName: Undefined<string>;
  avatarLink: Undefined<string>;
  companyName: Undefined<string>;
  jobTitle: Undefined<string>;
  userRole: Undefined<string>;
  text: Undefined<string>;
};

export default defineComponent({
  components: {
    AvatarEditor,
    DataTable,
    DeleteConfirmation
  },
  mixins: [validationMixin],
  validations: {
    feedbackForm: {
      userName: {
        required,
        maxLength: maxLength(30)
      },
      companyName: {
        maxLength: maxLength(30)
      },
      jobTitle: {
        maxLength: maxLength(30)
      },
      userRole: {
        required
      },
      feedbackText: {
        required,
        maxLength: maxLength(500)
      }
    }
  },
  setup() {
    const dataTable = ref<Nullable<DataTableType>>(null);
    const isDeleteConfirmationVisible = ref<boolean>(false);
    const feedbackIdToDelete = ref<Undefined<number>>(undefined);
    const avatarImage = ref<Nullable<string>>(null);
    const isAvatarChanged = ref<boolean>(false);

    const { mutate: addFeedbackMutation } = useAddFeedbackMutation({});
    const { mutate: editFeedbackMutation } = useEditFeedbackMutation({});
    const { result: allFeedbacks, refetch: refetchFeedbacks } =
      useGetAllFeedbacksQuery({});
    const userFeedbacks: ComputedRef<() => Feedback[]> = computed(
      () => allFeedbacks?.value?.get_all_feedbacks
    );

    const { mutate: deleteFeedback } = useDeleteFeedbackMutation({});

    const selectData = ref<{ label: UserRoleState; value: UserRoleState }[]>([
      {
        label: UserRoleState.Booker,
        value: UserRoleState.Booker
      },
      {
        label: UserRoleState.Vendor,
        value: UserRoleState.Vendor
      }
    ]);

    /**
     * Watch the userFeedbacks array and refresh the table data
     */
    watch(
      () => userFeedbacks.value,
      () => {
        if (userFeedbacks.value) {
          dataTable.value = userFeedbacks.value?.map(feedback => ({
            feedbackOrder: feedback?.feedback_id,
            userName: feedback?.user_name,
            avatarLink: feedback?.avatar_url,
            companyName: feedback?.user_company_name,
            jobTitle: feedback?.user_company_position,
            userRole: feedback?.user_role.toString(),
            text: feedback?.feedback
          }));
        }
      },
      { immediate: true }
    );

    /**
     * Remember the ID of the feedback and open the confirmation modal.
     * @param feedbackId
     */
    const onFeedbackDeleteRequest = (feedbackId: number): void => {
      feedbackIdToDelete.value = feedbackId;
      isDeleteConfirmationVisible.value = true;
    };

    /**
     * Delete the feedback after user confirmation.
     */
    const onFeedbackDelete = (): void => {
      if (!feedbackIdToDelete.value) return;

      deleteFeedback({ feedbackId: feedbackIdToDelete.value }, {})
        .then(() => {
          feedbackIdToDelete.value = undefined;
          refetchFeedbacks();
        })
        .catch(({ graphQLErrors }) => {
          feedbackIdToDelete.value = undefined;
          if (graphQLErrors) {
            console.log(graphQLErrors);
          }
        });
    };

    /**
     * Deep copy of the feedback form draft.
     */
    const feedbackForm = ref<feedbackFormType>(
      JSON.parse(JSON.stringify(feedbackFormDraft))
    );

    const feedbackFormMode = ref<'add' | 'edit'>('add');

    /**
     * @description
     * This function updates the sort order of the table
     * @param sortField
     * @param sort
     */
    const updateSort = ({ sortField, sort }): void => {
      dataTable.value = orderBy(dataTable.value, [sortField], [sort]);
    };

    const feedbackModalOpened = ref<boolean>(false);

    /**
     * Open the modal to add a new feedback.
     */
    const onAddNewFeedback = (): void => {
      feedbackFormMode.value = 'add';
      feedbackModalOpened.value = true;
    };

    /**
     * @description
     * This function triggers the GraphQL mutation to add a new feedback.
     * Available only for admin users.
     * After successful mutation, the feedbacks query is re-fetched.
     * @param form
     */
    const addNewFeedback = (form: Validation): void => {
      if (form.$invalid) {
        return;
      }

      const { userName, companyName, jobTitle, userRole, feedbackText } =
        feedbackForm.value;

      addFeedbackMutation({
        avatarImage: avatarImage.value,
        userName: userName,
        userCompanyName: companyName,
        userCompanyPosition: jobTitle,
        userRole: userRole,
        feedback: feedbackText
      })
        .then(() => {
          feedbackModalOpened.value = false;
          avatarImage.value = null;
          isAvatarChanged.value = false;
          form.$reset();
          feedbackForm.value = JSON.parse(JSON.stringify(feedbackFormDraft)); // reset the form
          refetchFeedbacks();
        })
        .catch(({ graphQLErrors }) => {
          console.log(graphQLErrors);
        });
    };

    /**
     * @description
     * Detect the avatar change.
     * @param action string
     */
    const onAvatarChange = (action: string): void => {
      if (action === 'removed' || action === 'updated') {
        isAvatarChanged.value = true;
      }
    };

    /**
     * @description
     * This function triggers the GraphQL mutation to edit the feedback.
     * Available only for admin users.
     * After successful mutation, the feedbacks query is re-fetched.
     * @param form
     */
    const editFeedback = (form: Validation): void => {
      if (form.$invalid) {
        return;
      }

      const {
        feedbackId,
        userName,
        companyName,
        jobTitle,
        userRole,
        feedbackText
      } = feedbackForm.value;

      if (!feedbackId) return;

      editFeedbackMutation({
        feedbackId: feedbackId,
        avatarImage: avatarImage.value,
        userName: userName,
        userCompanyName: companyName,
        userCompanyPosition: jobTitle,
        userRole: userRole,
        feedback: feedbackText,
        isAvatarChanged: isAvatarChanged.value
      })
        .then(() => {
          feedbackModalOpened.value = false;
          avatarImage.value = null;
          isAvatarChanged.value = false;
          form.$reset();
          feedbackForm.value = JSON.parse(JSON.stringify(feedbackFormDraft)); // reset the form
          refetchFeedbacks();
        })
        .catch(({ graphQLErrors }) => {
          console.log(graphQLErrors);
        });
    };

    /**
     * Open edit feedback modal
     * @param feedback DataTable row data
     */
    const onFeedbackUpdate = (feedback: DataTableType): void => {
      feedbackFormMode.value = 'edit';
      avatarImage.value = feedback.avatarLink;
      feedbackForm.value.feedbackId = feedback.feedbackOrder;
      feedbackForm.value.userName = feedback.userName;
      feedbackForm.value.companyName = feedback.companyName;
      feedbackForm.value.jobTitle = feedback.jobTitle;
      feedbackForm.value.userRole = feedback.userRole;
      feedbackForm.value.feedbackText = feedback.text;
      feedbackModalOpened.value = true;
    };

    const onModalClose = (): void => {
      avatarImage.value = null;
      isAvatarChanged.value = false;
      feedbackForm.value = JSON.parse(JSON.stringify(feedbackFormDraft)); // reset the form
    };

    return {
      avatarImage,
      dataTable,
      feedbackForm,
      feedbackFormMode,
      feedbackModalOpened,
      isDeleteConfirmationVisible,
      selectData,
      tableLabels,
      tableSettings: computed(() => FEEDBACK_DATA_TABLE_SETTINGS),
      userFeedbacks,
      UserRoleState,
      addNewFeedback,
      editFeedback,
      onAddNewFeedback,
      onAvatarChange,
      onFeedbackDelete,
      onFeedbackDeleteRequest,
      onFeedbackUpdate,
      onModalClose,
      updateSort
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.feedback-table {
  margin-top: 30px;

  .new-feedback-form {
    padding: 0 30px 30px;

    h1 {
      text-align: center;
    }

    &__avatar {
      display: flex;
      flex-direction: column;
      align-content: center;
      align-items: center;
      justify-content: center;

      span {
        margin-bottom: 20px;
        color: var.$dark-3;
      }
    }

    &__company-name,
    &__job-title,
    &__user-role,
    &__feedback-text,
    &__user-name {
      margin-top: 10px;
    }

    &__submit-button {
      margin-top: 20px;
    }
  }

  .avatar {
    border-radius: 50%;
    width: 100px;
  }

  .action-buttons {
    display: flex;
    flex-direction: row;

    .danger {
      margin-left: 15px;
    }
  }

  .table-title {
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: center;
    padding: 10px;
  }

  .modal__wrapper ::v-deep {
    .modal__popup {
      padding: 47px 0 0 !important;
    }
  }

  ::v-deep .feedback-table {
    width: 100%;

    .disabled {
      color: var.$dark-3;
    }

    tbody {
      @include mixins.font-14px-20lh-Regular;

      tr {
        border-bottom: var.$border-1-dark-4;
      }

      tr td {
        padding: 15px 0;
      }

      .column-0 {
        width: 6%;
      }

      .column-1,
      .column-2,
      .column-3,
      .column-4,
      .column-5 {
        width: 10%;
      }

      .column-6 {
        width: 50%;
      }
    }

    .header-item {
      cursor: pointer;
      color: var.$dark-3;
    }

    .th-wrapper {
      cursor: pointer;
      color: var.$dark-3;
    }

    .header-item .th-wrapper {
      @include mixins.font-12px-18lh-Bold-Upper;
      display: flex;
      width: 100%;
      height: 100%;
    }

    .header-item .th-wrapper .arrows-wrapper {
      display: flex;
      flex-direction: column;
      margin-left: 10px;
      justify-content: space-around;
    }

    .header-item .th-wrapper .arrows-wrapper.centralized {
      justify-content: center;
    }

    .arrow {
      width: 0;
      height: 0;
      border-left: 3px solid transparent;
      border-right: 3px solid transparent;
    }

    .arrow.up {
      border-bottom: var.$border-3-dark-7;
    }

    .arrow.down {
      border-top: var.$border-3-dark-7;
    }

    .activation-icon {
      color: var.$green-1;
    }

    .deactivation-icon {
      color: var.$red-1;
    }
  }
}
</style>
