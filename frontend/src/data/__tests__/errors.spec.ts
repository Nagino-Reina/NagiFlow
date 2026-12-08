import { describe, expect, it } from 'vitest'

import { i18n } from '@/plugins/i18n'

import { errorMessage } from '../errors'

const translator = i18n.global

describe('message of a failed request', () => {
  it('is the translated message of the code', () => {
    const problem = {
      type: 'about:blank',
      title: 'The request is not valid',
      status: 422,
      code: 'invalid_request',
    }
    expect(errorMessage(problem, translator)).toBe(translator.t('errors.invalid_request'))
    expect(errorMessage(problem, translator)).not.toContain('not valid')
  })

  it('fills the status into the message of an error of the server framework', () => {
    const problem = { type: 'about:blank', title: 'Not Found', status: 404, code: 'http_error' }
    expect(errorMessage(problem, translator)).toContain('404')
  })

  it('is the title and the detail when the code has no message', () => {
    const problem = {
      type: 'about:blank',
      title: 'Project not found',
      status: 404,
      detail: 'No project 7',
      code: 'project_not_found',
    }
    const message = errorMessage(problem, translator)
    expect(message).toContain('Project not found')
    expect(message).toContain('No project 7')
  })

  it('is the title alone when there is no detail either', () => {
    const problem = {
      type: 'about:blank',
      title: 'Task has ended',
      status: 409,
      code: 'task_ended',
    }
    expect(errorMessage(problem, translator)).toBe('Task has ended')
  })

  it('says the backend cannot be reached when the failure is not an error body', () => {
    expect(errorMessage(new TypeError('Failed to fetch'), translator)).toBe(
      translator.t('errors.unreachable'),
    )
    expect(errorMessage(undefined, translator)).toBe(translator.t('errors.unreachable'))
  })
})
