import { shallowRef } from 'vue'
import { defineStore } from 'pinia'

export interface Question {
  /** The action and its object. */
  title: string
  /** What is lost or sent. */
  body: string
  /** The things the question is about, when there are several. */
  items?: string[]
  /** The text of the button that goes ahead. */
  action: string
}

export interface NameQuestion {
  title: string
  label: string
  action: string
  /** The name as it is, when the question renames something. */
  initial?: string
}

export const useDialogsStore = defineStore('dialogs', () => {
  const question = shallowRef<(Question & { answer: (yes: boolean) => void }) | null>(null)
  const nameQuestion = shallowRef<
    (NameQuestion & { answer: (name: string | null) => void }) | null
  >(null)

  function confirm(asked: Question): Promise<boolean> {
    question.value?.answer(false)
    return new Promise((resolve) => {
      question.value = {
        ...asked,
        answer: (yes) => {
          question.value = null
          resolve(yes)
        },
      }
    })
  }

  /** Asks for the name of something new; null when the creator cancels. */
  function askName(asked: NameQuestion): Promise<string | null> {
    nameQuestion.value?.answer(null)
    return new Promise((resolve) => {
      nameQuestion.value = {
        ...asked,
        answer: (name) => {
          nameQuestion.value = null
          resolve(name)
        },
      }
    })
  }

  return { question, nameQuestion, confirm, askName }
})
