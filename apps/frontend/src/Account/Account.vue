<template>
  <section class="account-wrapper">
    <div v-if="user" class="account">
      <RoleSwitcher />
      <AvatarEditor
        :id="user.account_id"
        v-model="user.avatar_image"
        :memorizable="isAvatarSaving"
        @validated="avatarValidated"
        @memorized="avatarSaved"
      />

      <WMInput
        v-model="user.first_name"
        data-gtm="account_form_first_name_input"
        :label="$t('profile.account_page.first_name')"
        :error="errors.firstName"
        required
      />
      <WMInput
        v-model="user.last_name"
        data-gtm="account_form_last_name_input"
        :label="$t('profile.account_page.last_name')"
        :error="errors.lastName"
        required
      />

      <UserPhone
        v-model="user.phone"
        data-gtm="account_form_phone_number_input"
        :verified="user.phone_verified"
        @onSavingPhone="val => (savingPhone = val)"
        @onPhoneSaved="onPhoneSaved"
        @onPhoneSavingError="cancelInformingUserUpdated"
      />

      <UserEmail
        v-model="user.email"
        data-gtm="account_form_email_address_input"
        :verified="user.email_verified"
      />

      <FormSelect
        v-model="user.locale"
        data-gtm="account_form_user_language_selector"
        :label="$t('profile.account_page.preferred_language')"
        :options="languages"
        placeholder="$t('common.languages.dutch')"
      />
      <WMButton
        v-if="!user.organisation_id"
        data-gtm="account_form_account_deletion_button"
        color="danger"
        class="account-delete-button"
        icon-class-name="fa-solid fa-trash fa-xs"
        @click="isAccountDeletionModalOpened = true"
      >
        <span style="margin-left: 5px">{{
          $t('profile.account_page.account_delete_button')
        }}</span>
      </WMButton>
      <SaveFooter
        :on-revert="onRevertChanges"
        :on-save="onSaveChanges"
        :on-close="cancelInformingUserUpdated"
        :is-changed="hasChanges"
        :is-saved="isChangesSaved"
      />
    </div>
    <div v-else>Loading...</div>
    <AccountDeletion
      v-model="isAccountDeletionModalOpened"
      @action="handleAccountDelete"
      @close="isAccountDeletionModalOpened = false"
    />
  </section>
</template>

<script lang="ts">
import AvatarEditor from '@/Account/components/AvatarEditor.vue';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import UserPhone from '@/Account/components/UserPhone.vue';
import UserEmail from '@/Account/components/UserEmail.vue';
import AccountDeletion from '@/components/AccountDeletionModal.vue';
// TODO: Merge FormSelect component with Select from uikit
import FormSelect from '@/shared/components/form/FormSelect.vue';
import EventBus from '@/shared/services/eventBus';
import RoleSwitcher from '@/Account/components/RoleSwitcher.vue';
import {
  computed,
  defineComponent,
  ref,
  reactive,
  SetupContext,
  watch
} from '@vue/composition-api';
import { cloneDeep, isEmpty } from 'lodash';
import {
  useDeleteUserAccountMutation,
  UserRoleState
} from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { AccountRoutes } from '@/Account/const';
import { useToast } from 'vue-toastification/composition';

type UserFormErrors = {
  avatarImage: string;
  firstName: string;
  lastName: string;
};

export default defineComponent({
  components: {
    AccountDeletion,
    AvatarEditor,
    FormSelect,
    RoleSwitcher,
    SaveFooter,
    UserEmail,
    UserPhone
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const isAvatarSaving = ref<boolean>(false);
    const isInformingUserUpdated = ref<boolean>(false);
    const errors = reactive<UserFormErrors>({
      avatarImage: '',
      firstName: '',
      lastName: ''
    });
    const user = ref<any>({});
    const userBackup = ref<any>(cloneDeep(user.value));
    const storedUser = computed<any>(
      () => globalThis.$store.getters['$_app/user']
    );
    const savingPhone = ref<boolean>(false);
    const isAccountDeletionModalOpened = ref<boolean>(false);

    watch(
      () => storedUser.value,
      () => {
        if (storedUser.value && !savingPhone.value) {
          userBackup.value = cloneDeep(storedUser.value);
          user.value = cloneDeep(storedUser.value);
        }
      },
      { immediate: true }
    );

    const languages = computed<any>(() => [
      { label: root.$i18n.t('common.languages.dutch'), value: 'NL' },
      { label: root.$i18n.t('common.languages.english'), value: 'EN' }
    ]);

    const { mutate: mutateUserDeletion, onDone: onUserDeletionDone } =
      useDeleteUserAccountMutation();

    // =======================<METHODS>======================= //

    /**
     * Updating avatar validation error
     */
    const avatarValidated = (validationError: string): void => {
      errors.avatarImage = validationError || '';
    };

    /**
     * Emitting avatar saved event
     */
    const avatarSaved = (): void => {
      isAvatarSaving.value = false;

      // Emit event so the avatar will be changed in the Header component as well
      const imageUrl = user.value?.avatar_image;
      EventBus.$emit('avatarUpdated', imageUrl);

      const newUserData = changedUserData();
      if (isEmpty(newUserData)) {
        startInformingUserUpdated();
      } else {
        updateUser(newUserData)
          .then(startInformingUserUpdated)
          .catch(cancelInformingUserUpdated);
      }
    };

    const onPhoneSaved = (): void => {
      user.value.phone_verified = true;
      userBackup.value.phone_verified = true;
      startInformingUserUpdated();
    };

    /**
     * Reverts all changes
     */
    const onRevertChanges = (): void => {
      user.value = { ...userBackup.value };
      for (const key in errors) {
        errors[key] = '';
      }
    };

    /**
     * Chain of saving changes methods
     */
    const onSaveChanges = (): void => {
      saveChanges()
        .then(() => {
          globalThis.$store.dispatch('$_app/refetchUser');
          globalThis.$router.push(
            useGetLocalizedPath(
              `${AccountRoutes.PROFILE}/${AccountRoutes.ACCOUNT}`
            )
          );
          startInformingUserUpdated();
        })
        .catch(cancelInformingUserUpdated);
    };

    /**
     * Main save changes method
     */
    const saveChanges = (): any => {
      // Check for valid fields
      if (!checkValidFields()) {
        return Promise.reject();
      }

      // Check for avatar change and updating it
      if (isAvatarChanged()) {
        isAvatarSaving.value = true;

        return Promise.reject();
      }

      const newUserData = changedUserData();
      return isEmpty(newUserData) ? Promise.reject() : updateUser(newUserData);
    };

    const startInformingUserUpdated = (): void => {
      if (!savingPhone.value) {
        userBackup.value = cloneDeep(user.value);
      }
      savingPhone.value = false;
      isInformingUserUpdated.value = true;
    };

    /**
     * Closing changes saved footer label
     */
    const cancelInformingUserUpdated = (): void => {
      isInformingUserUpdated.value = false;
    };

    /**
     * Validation for name fields
     */
    const checkValidFields = (): boolean => {
      const requiredCode = 'common.errors.required';
      errors.firstName = user.value?.first_name
        ? ''
        : root.$i18n.t(requiredCode).toString();
      errors.lastName = user.value?.last_name
        ? ''
        : root.$i18n.t(requiredCode).toString();
      return Object.values(errors).every(error => error === '');
    };

    /**
     * Check if avatar has changed
     */
    const isAvatarChanged = (): boolean => {
      return userBackup.value?.avatar_image !== user.value?.avatar_image;
    };

    /**
     * Check for input fields change
     */
    const hasChanges = (): boolean => {
      if (JSON.stringify(user.value) === '{}' || !userBackup.value) {
        return false;
      }
      const changed =
        JSON.stringify(user.value) !== JSON.stringify(userBackup.value);

      if (isInformingUserUpdated.value && changed)
        isInformingUserUpdated.value = false;

      return changed;
    };

    const isChangesSaved = (): boolean => {
      return isInformingUserUpdated.value;
    };

    /**
     * Calculates the difference between new and old data and save the
     * difference as changed data of account
     */
    const changedUserData = (): any => {
      const valuesByFields = {
        first_name: user.value?.first_name || '',
        last_name: user.value?.last_name || '',
        locale: user.value?.locale || ''
      };

      return Object.fromEntries(
        Object.entries(valuesByFields).filter(
          ([field, value]) =>
            userBackup.value && userBackup.value[field] !== value
        )
      );
    };

    const updateUser = (userData: any): any => {
      return globalThis.$store.dispatch('$_app/updateUser', userData);
    };

    const handleAccountDelete = (): void => {
      mutateUserDeletion();
      globalThis.$store.dispatch('authentication/clearTokens');
    };

    const toast = useToast();
    onUserDeletionDone(() => {
      // Send event
      globalThis.$gtm.trackEvent({
        event: 'account_deleted',
        category: 'accounts',
        action: 'account_deleted',
        label: 'account_deleted',
        value: user.value.account_state,
        noninteraction: false
      });

      toast.success(root.$i18n.t('profile.account_page.account_deletion_modal.success_toast_message'));
    });

    return {
      errors,
      isAccountDeletionModalOpened,
      isAvatarSaving,
      languages,
      savingPhone,
      user,
      UserRoleState,
      avatarSaved,
      avatarValidated,
      cancelInformingUserUpdated,
      handleAccountDelete,
      hasChanges,
      isChangesSaved,
      onPhoneSaved,
      onRevertChanges,
      onSaveChanges
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.account {
  display: flex;
  flex-direction: column;
  max-width: 784px;
  padding-left: 100px;

  .form-input::v-deep {
    .label {
      margin: 12px 0;
    }
  }

  @media #{var.$small} {
    padding: 0 16px;
    max-width: none;
  }

  .account-modal__toggle {
    margin-bottom: 24px;
  }
  .secondary-button {
    width: fit-content;
  }

  .account-delete-button {
    margin-top: 30px;
  }
}
</style>
