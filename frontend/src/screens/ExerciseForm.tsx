import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react';

import {
  ApiError,
  createExercise,
  setExerciseImage,
  updateExercise,
  type Equipment,
  type Exercise,
  type ExerciseRequest,
  type MovementType,
  type Muscle,
  type RecordType,
  type WeightType,
} from '../api/client';
import { options, t, type TranslationKey } from '../i18n';
import { CropSheet } from './CropSheet';

interface Props {
  /** Absent when a new exercise is created. */
  exercise?: Exercise;
  onSaved: (id: number) => void;
}

function MuscleChips(props: {
  label: string;
  selected: Muscle[];
  onChange: (selected: Muscle[]) => void;
}) {
  const toggle = (muscle: Muscle) =>
    props.onChange(
      props.selected.includes(muscle)
        ? props.selected.filter((value) => value !== muscle)
        : [...props.selected, muscle],
    );

  return (
    <fieldset>
      <legend>{props.label}</legend>
      {options<Muscle>('muscle').map((muscle) => (
        <button
          key={muscle}
          type="button"
          className="chip"
          aria-pressed={props.selected.includes(muscle)}
          onClick={() => toggle(muscle)}
        >
          {t(`muscle.${muscle}`)}
        </button>
      ))}
    </fieldset>
  );
}

export function ExerciseForm({ exercise, onSaved }: Props) {
  const [data, setData] = useState<ExerciseRequest>({
    name: exercise?.name ?? '',
    primary_muscles: exercise?.primary_muscles ?? [],
    secondary_muscles: exercise?.secondary_muscles ?? [],
    equipment: exercise?.equipment ?? 'machine',
    movement_type: exercise?.movement_type ?? 'other',
    weight_type: exercise?.defaults.weight_type ?? 'total',
    is_compound: exercise?.is_compound ?? false,
    record_type: exercise?.record_type ?? 'weighted',
    has_distance: exercise?.has_distance ?? false,
  });
  const [problem, setProblem] = useState<TranslationKey>();
  const [saving, setSaving] = useState(false);
  // undefined: the picture stays as it is; null: it is removed; a blob: a new one.
  const [photo, setPhoto] = useState<Blob | null | undefined>(undefined);
  const [preview, setPreview] = useState<string | undefined>(exercise?.images[0]);
  // The photo being framed: the chosen file, or the saved picture to frame again.
  const [framing, setFraming] = useState<Blob>();
  // The file as it was chosen, so the frame can be changed later without losing the cut-off parts.
  const original = useRef<Blob>(undefined);
  const picker = useRef<HTMLInputElement>(null);
  const created = useRef<number>(undefined);

  const blobUrl = useRef<string>(undefined);
  const show = (url: string | undefined) => {
    if (blobUrl.current) URL.revokeObjectURL(blobUrl.current);
    blobUrl.current = url?.startsWith('blob:') ? url : undefined;
    setPreview(url);
  };
  useEffect(
    () => () => {
      if (blobUrl.current) URL.revokeObjectURL(blobUrl.current);
    },
    [],
  );

  const choose = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    original.current = file;
    setFraming(file);
  };

  const reframe = async () => {
    try {
      original.current ??= await (await fetch(preview ?? '')).blob();
      setFraming(original.current);
    } catch {
      setProblem('notSaved');
    }
  };

  const framed = (picture: Blob) => {
    setPhoto(picture);
    show(URL.createObjectURL(picture));
    setProblem(undefined);
    setFraming(undefined);
  };

  const removePhoto = () => {
    setPhoto(exercise?.images.length ? null : undefined);
    original.current = undefined;
    show(undefined);
  };

  const change = (changes: Partial<ExerciseRequest>) => {
    setData((current) => ({ ...current, ...changes }));
    setProblem(undefined);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!data.name.trim() || data.primary_muscles.length === 0) {
      setProblem('form.required');
      return;
    }
    setSaving(true);
    try {
      // A retry after a failed picture must not create the exercise twice.
      const id = exercise?.id ?? created.current ?? (await createExercise(data)).id;
      created.current = id;
      if (exercise) await updateExercise(id, data);
      if (photo !== undefined) await setExerciseImage(id, photo);
      onSaved(id);
    } catch (error) {
      setProblem(error instanceof ApiError && error.status === 409 ? 'form.duplicate' : 'notSaved');
      setSaving(false);
    }
  };

  return (
    <form className="stack" onSubmit={(event) => void submit(event)}>
      <h1>{t(exercise ? 'form.editTitle' : 'form.newTitle')}</h1>
      <label>
        {t('form.name')}
        <input
          value={data.name}
          maxLength={120}
          onChange={(event) => change({ name: event.target.value })}
        />
      </label>
      <MuscleChips
        label={t('form.primary')}
        selected={data.primary_muscles}
        onChange={(primary_muscles) => change({ primary_muscles })}
      />
      <MuscleChips
        label={t('form.secondary')}
        selected={data.secondary_muscles}
        onChange={(secondary_muscles) => change({ secondary_muscles })}
      />
      <label>
        {t('form.equipment')}
        <select
          value={data.equipment}
          onChange={(event) => change({ equipment: event.target.value as Equipment })}
        >
          {options<Equipment>('equipment').map((value) => (
            <option key={value} value={value}>
              {t(`equipment.${value}`)}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t('form.movement')}
        <select
          value={data.movement_type}
          onChange={(event) => change({ movement_type: event.target.value as MovementType })}
        >
          {options<MovementType>('movement').map((value) => (
            <option key={value} value={value}>
              {t(`movement.${value}`)}
            </option>
          ))}
        </select>
      </label>
      {!exercise && (
        <label>
          {t('form.recordType')}
          <select
            value={data.record_type}
            onChange={(event) => change({ record_type: event.target.value as RecordType })}
          >
            {options<RecordType>('recordType').map((value) => (
              <option key={value} value={value}>
                {t(`recordType.${value}`)}
              </option>
            ))}
          </select>
        </label>
      )}
      {data.record_type === 'cardio' && (
        <label className="check">
          <input
            type="checkbox"
            checked={data.has_distance}
            onChange={(event) => change({ has_distance: event.target.checked })}
          />
          <span>{t('form.hasDistance')}</span>
        </label>
      )}
      {data.record_type === 'weighted' && (
        <label>
          {t('form.weightType')}
          <select
            value={data.weight_type}
            onChange={(event) => change({ weight_type: event.target.value as WeightType })}
          >
            {options<WeightType>('weightType').map((value) => (
              <option key={value} value={value}>
                {t(`weightType.${value}`)}
              </option>
            ))}
          </select>
        </label>
      )}
      <label className="check">
        <input
          type="checkbox"
          checked={data.is_compound}
          onChange={(event) => change({ is_compound: event.target.checked })}
        />
        {t('form.compound')}
      </label>
      <div className="photo-field">
        <span>{t('form.photo')}</span>
        {preview && <img className="photo" src={preview} alt="" />}
        <div className="row">
          <button type="button" className="secondary" onClick={() => picker.current?.click()}>
            {t(preview ? 'form.photoChange' : 'form.photoAdd')}
          </button>
          {preview && (
            <button type="button" className="secondary" onClick={() => void reframe()}>
              {t('form.photoFrame')}
            </button>
          )}
          {preview && (
            <button type="button" className="secondary" onClick={removePhoto}>
              {t('form.photoRemove')}
            </button>
          )}
        </div>
        <input
          ref={picker}
          type="file"
          accept="image/*"
          hidden
          onChange={(event) => void choose(event)}
        />
      </div>
      {problem && <p className="error">{t(problem)}</p>}
      <button type="submit" disabled={saving}>
        {t('save')}
      </button>
      {framing && (
        <CropSheet source={framing} onDone={framed} onClose={() => setFraming(undefined)} />
      )}
    </form>
  );
}
