import { Star, StarBorder } from '@mui/icons-material';
import { Box, Typography, Rating as MuiRating } from '@mui/material';

interface RatingStarsProps {
  value: number;
  total?: number;
  readOnly?: boolean;
  showCount?: boolean;
  size?: 'small' | 'medium' | 'large';
  onChange?: (value: number) => void;
}

export const RatingStars = ({
  value,
  total,
  readOnly = true,
  showCount = true,
  size = 'medium',
  onChange,
}: RatingStarsProps) => {
  return (
    <Box display="flex" alignItems="center" gap={1}>
      <MuiRating
        value={value}
        precision={0.5}
        readOnly={readOnly}
        size={size}
        onChange={(_, newValue) => {
          if (onChange && newValue !== null) {
            onChange(newValue);
          }
        }}
        icon={<Star fontSize="inherit" />}
        emptyIcon={<StarBorder fontSize="inherit" />}
      />
      {showCount && total !== undefined && (
        <Typography variant="body2" color="text.secondary">
          ({total})
        </Typography>
      )}
    </Box>
  );
};
