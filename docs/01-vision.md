# 01 Vision & Scope

> Doc ID: NF-01

NagiFlow is a production tool for independent creators, built around the workflows of AI multimedia generation. This document states the problem it solves, what it aims for, what it leaves out, and the principles that every later document has to respect.

The production flows are in [02 User Flows](02-user-flows.md); the numbered requirements, including the baseline computer the tool has to run on, are in [03 Requirements](03-requirements.md).

## 1. Problem

### 1.1 Who has the problem

An independent creator who makes several kinds of media on their own computer with the help of AI generation: narrated audio such as audiobooks, images, videos, character animation and 3D animation. One person carries each piece of work from planning to the finished output.

### 1.2 Problems to solve

1. **Too many tools, each with its own interface and workflow.** Production means switching between separate tools for image generation, voice conversion, speech synthesis, 3D, character rigging and video editing, for example Stable Diffusion WebUI Forge, RVC, GPT-SoVITS, Blender, Live2D and CapCut.
2. **The kinds of work overlap heavily but are done separately.** Script text, fine-tuned models and art assets have no shared management. AI generation, video editing and skeletal animation, including automatic breathing and blinking, recur in different kinds of work.
3. **AI assistants cannot operate these tools in a consistent way**, while creators increasingly produce content together with an AI assistant.

### 1.3 Why now

Working with AI has lowered the cost of development enough that defining a framework of one's own is feasible.

## 2. Vision

Day-to-day production needs only this tool. Audiobooks, videos, images and character animation are made in one interface with one way of working; scripts, models and assets made for one kind of work are at hand for the others; and an AI assistant can do through conversation whatever the creator can do in the interface. Software as deep as Live2D or Blender can be covered only as far as cost allows, and [03 Requirements](03-requirements.md) sets that limit item by item.

## 3. Goals

1. One tool completes each kind of work listed below, with a consistent interface and way of working.
2. Script text, fine-tuned models and art assets are managed in one place and shared across the kinds of work.
3. An AI assistant can operate the tool through conversation and complete the same work as the creator does in the interface.
4. External generation engines can be replaced or added without changing the production flows.

The kinds of work, in the order in which the tool is built to support them:

1. **Audiobooks in a particular person's voice.** A voice model is fine-tuned from that person's recordings, and the narration is generated from a manuscript, reviewed and delivered as audio files.
2. **AI images.** Images are generated, selected and refined; image models are fine-tuned for a character or a theme.
3. **Videos.** Narration, visuals and subtitles are prepared from a script and assembled into a video.
4. **Character videos.** The same as the previous kind, with an animated character whose mouth follows the speech and who breathes, blinks and moves naturally.
5. **3D animation**, made by connecting Blender.

A goal is met for a kind of work when that work passes its acceptance conditions in [03 Requirements](03-requirements.md).

## 4. Non-Goals

1. **No reimplementation of model inference.** The step in which a model actually computes is used from the external engine as it is.
2. **No training of base models from scratch.** Only fine-tuning, for example a speech model from a person's recordings or an image model from pictures.
3. **No multi-user collaboration, accounts or permissions, and no online service.** The tool is used by one person on their own computer.
4. **No phone or tablet version.** Only a browser on a desktop or laptop computer.
5. **No editor for hand drawing or photo retouching.** The tool does not replace software such as Krita or Photoshop. Repainting part of an image with AI is generation and is not excluded by this item.
6. **No uploading to or managing of publishing platforms.** No video-platform dashboard and no scheduled publishing; the tool's work ends with an output file.
7. **No management of jobs and clients.** No quotations, contracts or payments.
8. **No management of what an AI assistant is allowed to do.** Which operations need the creator's consent first is decided by the external AI system through its own settings.

## 5. Design Principles

1. **The tool is built around the workflows of AI multimedia generation.** It provides the functions of those workflows itself by default. Only a function that is hard to make compatible, or too large and complex, is done by connecting an existing external tool, for example Blender.
2. **The project defines its own framework and flows.** It studies existing projects, takes the parts that have value, and defines suitable flows and interfaces: screens, data and functions.
3. **An external engine becomes a module that fits this framework.** A module provides one thing: given input and parameters, run once and return the output. The engine's own interface and usage flow are not reused. Differences between engines then do not reach the production flows, and an engine update affects only its module.
4. **Open standards and formats are preferred**, provided they meet the need without a serious built-in limitation.
5. **No project of unknown origin or one that is hard to verify serves as a base.** A project of uncertain quality may still be analysed for the parts that have value.
6. **Character animation is not centred on Live2D**, to avoid being bound by one vendor's licence terms. The direction is a skeletal animation framework that supports both 2D and 3D, with import or conversion of external assets into the framework's own files.
7. **The project is public on GitHub.** The licences of the components and assets it uses must allow that.
8. **Computation runs on the creator's computer by default; another host or a cloud host is optional.** Work the computer cannot run can be assigned to another host or a cloud host without changing the flow or the interface.
9. **An asset can be marked as not to leave the machine.** The tool then sends it nowhere outside the local computer, including cloud hosts and AI assistants; an AI assistant receives only an identifier and the description it needs. When work that contains such an asset is assigned outside the local computer, the tool blocks it and says why.
10. **AI assistants get a stable interface for operating the tool.** The interface states the nature of each operation: read only, makes a change, cannot be undone, or sends something off the machine. The external AI system sets its own consent rules from that. Every action records whether it came from the screen or from this interface.
11. **Editing, management and local generation work without a network.** A network is needed only to download engines, models or assets and to assign work to a cloud host. The tool does not connect outward on its own: it sends no usage data, and the scripts and fonts its screens use are installed with it.
12. **Everything the tool takes in or produces is an asset, and any asset can be the goal.** Content imported from outside, content produced by a module and content produced by editing are handled alike. An asset is not treated only as a step towards a larger piece of work: a transcript, a generated image or a generated piece of speech can be what the creator came for, and is imported, edited, generated and exported on its own.
## 6. Stakeholders

| Role | Concern |
|------|---------|
| Creator (the main user) | An independent creator working alone from planning to finished output. Wants to produce every kind of work with less tool switching and less repeated effort. |
| AI assistant | An external AI that operates the tool on the creator's instructions. Needs the same operations as the screen offers. |
| Other creators and developers | People who get the project from GitHub. Want to install it from the documentation, point it at their own models and engines, and run it. |
| People who commission work or supply material | The result matches what was agreed and arrives on time. Recordings and other material they supply are used only for the agreed purpose. |
| Audiences | The content is correct and understandable. |
| Rights holders of assets and engines | Assets and software are used under their own licence terms. |

What other creators and developers can expect: the tool can be installed and run by following the documentation. There is no support, no promise to answer questions, and no promise that it runs on every kind of hardware. For that reason settings never hard-code the paths of one particular computer, and the installation instructions are maintained.
