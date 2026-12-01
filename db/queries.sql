-- Считает опубликованные мероприятия по каждому клубу, включая клубы без афиши.
SELECT c.name, count(e.id) AS published
FROM clubs c
LEFT JOIN events e ON e.club_id = c.id AND e.status = 'published'
GROUP BY c.id
ORDER BY published DESC, c.name;

-- Собирает клубы каждого организатора в одну строку по алфавиту.
SELECT u.full_name, string_agg(c.name, ', ' ORDER BY c.name) AS clubs
FROM users u
LEFT JOIN club_organizers co ON co.user_id = u.id
LEFT JOIN clubs c ON c.id = co.club_id
WHERE u.role = 'organizer'
GROUP BY u.id
ORDER BY u.full_name;

-- Выводит пользователей с двумя или более активными записями.
SELECT u.full_name, count(*) AS count
FROM users u
JOIN registrations r ON r.user_id = u.id AND r.status = 'active'
GROUP BY u.id
HAVING count(*) >= 2
ORDER BY u.full_name;

-- Считает по каждой аудитории часы в пределах ноября по Томску.
WITH november AS (
    SELECT timestamptz '2026-11-01 00:00+07' AS month_start,
           timestamptz '2026-12-01 00:00+07' AS month_end
)
SELECT r.name,
       round(coalesce(sum(extract(epoch FROM least(e.ends_at, n.month_end)
                                             - greatest(e.starts_at, n.month_start)))
                      FILTER (WHERE e.id IS NOT NULL), 0) / 3600, 2) AS hours
FROM rooms r
CROSS JOIN november n
LEFT JOIN events e ON e.room_id = r.id
                  AND e.status IN ('pending', 'published')
                  AND e.starts_at < n.month_end AND e.ends_at > n.month_start
GROUP BY r.id
ORDER BY hours DESC, r.name;

-- Выводит мероприятия с тегом IT в порядке начала.
SELECT e.title, e.starts_at
FROM events e
JOIN event_tags et ON et.event_id = e.id
JOIN tags t ON t.id = et.tag_id
WHERE t.name = 'IT'
ORDER BY e.starts_at, e.id;
