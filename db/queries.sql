-- 1. Все клубы, включая клубы без опубликованных мероприятий.
SELECT c.name, count(e.id) AS published
FROM clubs c
LEFT JOIN events e ON e.club_id = c.id AND e.status = 'published'
GROUP BY c.id, c.name
ORDER BY published DESC, c.name;

-- 2. Организаторы и названия их клубов по алфавиту в одной строке.
SELECT u.full_name, string_agg(c.name, ', ' ORDER BY c.name) AS clubs
FROM users u
LEFT JOIN club_organizers co ON co.user_id = u.id
LEFT JOIN clubs c ON c.id = co.club_id
WHERE u.role = 'organizer'
GROUP BY u.id, u.full_name
ORDER BY u.full_name;

-- 3. Студенты с двумя и более активными записями.
SELECT u.full_name, count(*) AS count
FROM users u
JOIN registrations r ON r.user_id = u.id AND r.status = 'active'
WHERE u.role = 'student'
GROUP BY u.id, u.full_name
HAVING count(*) >= 2
ORDER BY u.full_name;

-- 4. Часы занятости в ноябре по Томску. Пересекающие границу месяца интервалы обрезаются.
SELECT r.name,
       round(coalesce(sum(extract(epoch FROM (
           least(e.ends_at, timestamptz '2026-12-01 00:00+07') -
           greatest(e.starts_at, timestamptz '2026-11-01 00:00+07')
       )) / 3600), 0)::numeric, 2) AS hours
FROM rooms r
LEFT JOIN events e ON e.room_id = r.id
    AND e.status IN ('pending', 'published')
    AND e.starts_at < timestamptz '2026-12-01 00:00+07'
    AND e.ends_at > timestamptz '2026-11-01 00:00+07'
GROUP BY r.id, r.name
ORDER BY hours DESC, r.name;

-- 5. Мероприятия с тегом IT по времени начала.
SELECT e.title, e.starts_at
FROM events e
JOIN event_tags et ON et.event_id = e.id
JOIN tags t ON t.id = et.tag_id
WHERE t.name = 'IT'
ORDER BY e.starts_at, e.id;
